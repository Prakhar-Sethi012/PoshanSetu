from pathlib import Path
import pytest

from app.analytics.router import district_summary, supply_forecast
from app.analytics.supply_forecast import compute_supply_forecast
from app.main import app
from app.notifications.dispatcher import SafeNotificationPayload, render_and_dispatch_notification
from app.notifications.firewall import assert_no_pii_in_template_vars
from app.notifications.router import dispatch_safe_notification, list_notification_templates
from app.shared.enums import UrgencyTier
from app.shared.notify_stub import StubNotificationDispatcher
from app.voice.clinical_voice_parser import VoiceTriageRequest, parse_clinical_voice
from app.voice.router import supported_languages, voice_triage
from scripts.seed_gadchiroli import generate_gadchiroli_dataset


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def test_voice_triage_marathi_and_hindi_offline_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BHASHINI_API_KEY", raising=False)
    monkeypatch.delenv("BHASHINI_USER_ID", raising=False)

    mr_req = VoiceTriageRequest(
        pseudonym_id="PS-GDC-VOICE1",
        awc_id="AWC-GDC-001",
        language="mr",
        transcript_text="मुलाचे वजन 6.4 किलो आणि उंची 71 सेमी आहे, पायावर सूज आहे",
    )
    mr_res = _run_sync_no_await(voice_triage(mr_req))
    assert mr_res.mode == "offline_fallback"
    assert mr_res.extracted_measurements["weight_kg"] == 6.4
    assert mr_res.extracted_measurements["height_cm"] == 71.0
    assert mr_res.extracted_measurements["oedema_grade"] == "+"
    assert "PHC" in mr_res.spoken_guidance_text

    hi_req = VoiceTriageRequest(
        pseudonym_id="PS-GDC-VOICE2",
        awc_id="AWC-GDC-002",
        language="hi",
        transcript_text="वजन 8.2 किलोग्राम और ऊंचाई 74 सेमी, बुखार है",
    )
    hi_res = parse_clinical_voice(hi_req)
    assert hi_res.extracted_measurements["weight_kg"] == 8.2
    assert hi_res.extracted_measurements["height_cm"] == 74.0
    assert "HIGH_FEVER" in hi_res.extracted_danger_signs

    langs = _run_sync_no_await(supported_languages())
    assert {item["code"] for item in langs} == {"en", "hi", "mr", "gon"}


def test_notification_pii_firewall_and_multilingual_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MOCK_SMS", "false")
    valid_payload = SafeNotificationPayload(
        pseudonym_id="PS-GDC-617604",
        template_code="EXPRESS_SAM_REFERRAL",
        language="mr",
        urgency=UrgencyTier.EXPRESS,
        awc_name="AWC Porla",
        village_name="Porla",
        visit_window="24h",
        action_summary="Immediate NRC assessment required",
    )
    res = _run_sync_no_await(
        render_and_dispatch_notification(None, valid_payload, dispatcher=StubNotificationDispatcher())
    )
    assert res["notif_id"].startswith("stub-notif-")
    assert "PS-GDC-617604" in res["rendered_body"]
    assert "तातडीचे" in res["rendered_body"]

    # Smuggling 10-digit Indian mobile number must raise PII_LEAK_BLOCKED
    with pytest.raises(ValueError, match="PII_LEAK_BLOCKED"):
        assert_no_pii_in_template_vars(
            SafeNotificationPayload(
                pseudonym_id="PS-GDC-617604",
                template_code="EXPRESS_SAM_REFERRAL",
                language="en",
                action_summary="Call guardian at 9876543210 immediately",
            )
        )

    # Smuggling 14-digit ABHA number must raise PII_LEAK_BLOCKED
    with pytest.raises(ValueError, match="PII_LEAK_BLOCKED"):
        assert_no_pii_in_template_vars(
            SafeNotificationPayload(
                pseudonym_id="PS-GDC-617604",
                template_code="EXPRESS_SAM_REFERRAL",
                language="en",
                village_name="Porla 12345678901234",
            )
        )

    templates = _run_sync_no_await(list_notification_templates())
    assert "EXPRESS_SAM_REFERRAL" in templates
    assert set(templates["EXPRESS_SAM_REFERRAL"]) == {"en", "gon", "hi", "mr"}

    route_paths = {getattr(r, "path", None) for r in app.routes}
    assert "/api/v1/voice/triage" in route_paths
    assert "/api/v1/webhooks/dispatch-safe" in route_paths
    assert "/api/v1/analytics/district-summary" in route_paths
    assert "/api/v1/analytics/supply-forecast" in route_paths

    # Endpoint smoke check
    ep_res = _run_sync_no_await(dispatch_safe_notification(valid_payload))
    assert ep_res["notif_id"].startswith("stub-notif-")


def test_district_summary_and_supply_forecast() -> None:
    kpi = _run_sync_no_await(district_summary())
    assert kpi.total_children == 6000
    assert 18.0 <= kpi.wasting_pct <= 22.0
    assert kpi.scale_drift_alerts == 2
    assert kpi.digit_heaping_alerts == 5

    forecasts = _run_sync_no_await(supply_forecast())
    assert len(forecasts) == 12
    assert sum(f.rutf_sachets_30d for f in forecasts) > 0
    assert sum(f.ifa_tablets_30d for f in forecasts) > 0
    assert any(f.rutf_stockout_alert for f in forecasts)

    # Explicit low-stock test (< 14 days)
    from datetime import date

    ds = generate_gadchiroli_dataset(reference_date=date(2026, 11, 27), seed=42)
    low_stock_fc = compute_supply_forecast(
        ds,
        current_rutf_stock_by_block={"GDC-BLK-01": 50},
        current_ifa_stock_by_block={"GDC-BLK-01": 10},
    )
    blk1 = next(f for f in low_stock_fc if f.block_id == "GDC-BLK-01")
    assert blk1.rutf_stockout_alert is True
    assert blk1.ifa_stockout_alert is True


def test_phase4_modules_have_zero_pii_vault_references() -> None:
    app_dir = Path(__file__).resolve().parents[2] / "app"
    for mod in ("voice", "notifications", "analytics"):
        for py_file in (app_dir / mod).glob("*.py"):
            src = py_file.read_text(encoding="utf-8").lower()
            assert "pii_vault" not in src, f"Forbidden pii_vault reference in {mod}/{py_file.name}"
