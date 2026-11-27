from __future__ import annotations

from pydantic import BaseModel, Field

from app.quality.who_lms import WhoZScoreResult
from app.shared.enums import BivRootCause

_ACTION_HINTS: dict[BivRootCause, str] = {
    BivRootCause.SUSPECT_HEIGHT: "Check height/length measurement",
    BivRootCause.SUSPECT_WEIGHT: "Check weight measurement",
    BivRootCause.SUSPECT_DOB_AGE: "Check locked DOB / age error",
    BivRootCause.SUSPECT_MULTIPLE: "Re-verify weight, height, and DOB",
}


class BivAssessment(BaseModel):
    passed: bool
    error_codes: list[str] = Field(default_factory=list)
    biv_root_cause: BivRootCause | None = None
    biv_action_hint: str | None = None


def check_biv(zscores: WhoZScoreResult) -> BivAssessment:
    """Apply WHO 2006 BIV cutoffs and map flagged Z-score patterns to BivRootCause."""
    error_codes: list[str] = []

    if zscores.whz is not None and (zscores.whz < -5.0 or zscores.whz > 5.0):
        error_codes.append("ERR_BIV_WHZ")
    if zscores.waz is not None and (zscores.waz < -6.0 or zscores.waz > 5.0):
        error_codes.append("ERR_BIV_WAZ")
    if zscores.haz is not None and (zscores.haz < -6.0 or zscores.haz > 6.0):
        error_codes.append("ERR_BIV_HAZ")
    if zscores.baz is not None and (zscores.baz < -5.0 or zscores.baz > 5.0):
        error_codes.append("ERR_BIV_BAZ")

    if not error_codes:
        return BivAssessment(passed=True)

    whz_bad = "ERR_BIV_WHZ" in error_codes
    waz_bad = "ERR_BIV_WAZ" in error_codes
    haz_bad = "ERR_BIV_HAZ" in error_codes

    if haz_bad and not waz_bad:
        # WHO Flag 4: HAZ extreme (or HAZ + WHZ extreme) with WAZ normal
        root_cause = BivRootCause.SUSPECT_HEIGHT
    elif waz_bad and whz_bad and not haz_bad:
        # WHO Flag 5: WAZ + WHZ extreme with HAZ normal
        root_cause = BivRootCause.SUSPECT_WEIGHT
    elif waz_bad and haz_bad and not whz_bad:
        # WHO Flag 6: WAZ + HAZ extreme with WHZ normal
        root_cause = BivRootCause.SUSPECT_DOB_AGE
    else:
        root_cause = BivRootCause.SUSPECT_MULTIPLE

    return BivAssessment(
        passed=False,
        error_codes=error_codes,
        biv_root_cause=root_cause,
        biv_action_hint=_ACTION_HINTS[root_cause],
    )
