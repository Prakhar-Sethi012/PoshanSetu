import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, apiClient } from "../../../api/client";
import type {
  CaseListResponse,
  HandoverEvent,
  HandoverListResponse,
  NoQrReason,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { QrInput } from "../../../core/ui/capture";
import { Choices, Notice, Tag, TextField } from "../../../core/ui/forms";
import { Empty, FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { HoldButton } from "../../../core/ui/proof";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../ChildPages";
import { ChildQrReissueBox, wrongKind } from "../RationPages";

const NO_QR_REASONS: NoQrReason[] = ["CARD_FORGOTTEN", "CARD_LOST", "NOT_ISSUED_YET"];

export default function AshaCosignPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();

  const [selectedId, setSelectedId] = useState<string>("");
  const [hasQr, setHasQr] = useState<"yes" | "no">("no");
  const [childQr, setChildQr] = useState("");
  const [noQrReason, setNoQrReason] = useState<NoQrReason>("CARD_LOST");
  const [notes, setNotes] = useState("");

  const [result, reload] = useLoad(`asha-cosign:${principal.user_id}`, async () => {
    const [pendingRes, allRes, casesRes] = await Promise.all([
      apiClient.get<HandoverListResponse>("/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50"),
      apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50"),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(() => ({
        items: [],
        total: 0,
        limit: 50,
        offset: 0,
      })),
    ]);

    const nameMap = new Map<string, { child: string | null; mother: string | null }>();
    for (const c of casesRes.items) {
      if ("child_name" in c) {
        nameMap.set(c.pseudonym_id, { child: c.child_name ?? null, mother: c.mother_name ?? null });
      }
    }

    const pending = pendingRes.items
      .filter((h) => h.status === "PENDING_BENEFICIARY_ACK")
      .sort((a, b) => Number(a.child_qr_present) - Number(b.child_qr_present));

    const completed = allRes.items.filter(
      (h) =>
        h.acknowledgement_method === "INDEPENDENT_ASHA_CORROBORATION" ||
        h.verification_path === "ASHA_COSIGN",
    );

    return { pending, completed, nameMap };
  });

  const selectItem = (item: HandoverEvent) => {
    setSelectedId(item.handover_id);
    setHasQr(item.child_qr_present ? "yes" : "no");
    setNoQrReason((item.no_qr_reason as NoQrReason) ?? "CARD_LOST");
    setChildQr("");
    submit.setErrorKey("");
  };

  const confirmWitness = () => {
    if (!selectedId) return submit.setErrorKey("choose_ration");
    if (hasQr === "yes") {
      if (!childQr.trim()) return submit.setErrorKey("scan_child");
      if (wrongKind(childQr.trim(), "C")) return submit.setErrorKey("not_child_card");
    } else if (!noQrReason) {
      return submit.setErrorKey("choose_no_qr_reason");
    }

    void submit.run(async () => {
      try {
        await apiClient.post("/api/v1/handovers/asha-cosign", {
          handover_id: selectedId,
          child_qr_present: hasQr === "yes",
          child_qr_payload: hasQr === "yes" ? childQr.trim() : null,
          no_qr_reason: hasQr === "no" ? noQrReason : null,
          device_id: apiClient.getDeviceId(),
          notes: notes.trim() || null,
        });
      } catch (error) {
        if (error instanceof ApiError && error.status === 403) return submit.setErrorKey("asha_only");
        if (error instanceof ApiError && error.status === 409) return submit.setErrorKey("same_device");
        throw error;
      }
      toast(t("ration.ack_INDEPENDENT_ASHA_CORROBORATION"));
      setSelectedId("");
      setChildQr("");
      setNotes("");
      reload();
    });
  };

  return (
    <Screen nav>
      <Header title={t("asha.cosign_page_title")} backTo="/asha/home" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ pending, completed, nameMap }) => {
            const activeItem =
              pending.find((h) => h.handover_id === selectedId) ?? pending[0] ?? null;

            return (
              <>
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="card flex flex-col items-start p-3">
                    <span className="text-2xl font-bold text-warn">{pending.length}</span>
                    <span className="text-sm font-bold">{t("asha.card_pending_cosign")}</span>
                  </div>
                  <div className="card flex flex-col items-start p-3">
                    <span className="text-2xl font-bold text-ok">{completed.length}</span>
                    <span className="text-sm font-bold">{t("ration.VERIFIED_BY_ASHA_COSIGN")}</span>
                  </div>
                </div>

                <SectionTitle icon="box">{t("ration.PENDING_BENEFICIARY_ACK")}</SectionTitle>
                {pending.length === 0 ? (
                  <Empty>{t("cosign.none")}</Empty>
                ) : (
                  <>
                    {pending.map((item) => {
                      const names = nameMap.get(item.pseudonym_id);
                      const isSelected = activeItem?.handover_id === item.handover_id;
                      return (
                        <button
                          key={item.handover_id}
                          type="button"
                          aria-pressed={isSelected}
                          className={`flex min-h-[76px] flex-col gap-1.5 rounded-2xl border-2 bg-card p-4 text-left ${
                            isSelected ? "border-brand-dark" : "border-line"
                          }`}
                          onClick={() => selectItem(item)}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <p className="font-bold">
                                {names?.child ?? item.pseudonym_id} ({item.pseudonym_id})
                              </p>
                              <p className="text-sm text-muted">
                                {item.handover_id}
                                {names?.mother ? ` · ${t("person.mother", { name: names.mother })}` : ""}
                              </p>
                            </div>
                            <div className="flex flex-wrap justify-end gap-1">
                              {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                              <Tag tone="warn">{t("ration.ack_PENDING")}</Tag>
                            </div>
                          </div>
                          <p className="text-xs text-muted">
                            {item.item_type.replace(/_/g, " ")} (1 pkt) · {dateText(item.initiated_at)}
                            {item.no_qr_reason ? ` · ${t(`ration.${item.no_qr_reason}`)}` : ""}
                          </p>
                        </button>
                      );
                    })}

                    {activeItem && (
                      <section className="card flex flex-col gap-4 p-4">
                        <h3 className="font-bold">
                          {activeItem.handover_id} · {activeItem.pseudonym_id}
                        </h3>
                        <Notice tone="grey" icon="shield">
                          {t("asha.cosign_witness_rule")}
                        </Notice>
                        <Choices
                          label={t("ration.qr_question")}
                          value={hasQr}
                          options={[
                            { value: "yes", label: t("ration.qr_yes") },
                            { value: "no", label: t("ration.qr_no") },
                          ]}
                          onChange={(choice) => {
                            setHasQr(choice);
                            if (!selectedId) setSelectedId(activeItem.handover_id);
                          }}
                        />
                        {hasQr === "yes" ? (
                          <QrInput
                            kind="C"
                            label={t("ration.step1")}
                            value={childQr}
                            allowPhoto={false}
                            onChange={(val) => {
                              setChildQr(val);
                              if (!selectedId) setSelectedId(activeItem.handover_id);
                            }}
                          />
                        ) : (
                          <>
                            <Choices
                              label={t("ration.no_qr_reason")}
                              value={noQrReason}
                              options={NO_QR_REASONS.map((r) => ({
                                value: r,
                                label: t(`ration.${r}`),
                              }))}
                              onChange={setNoQrReason}
                            />
                            <ChildQrReissueBox
                              pseudonymId={activeItem.pseudonym_id}
                              awcId={activeItem.awc_id}
                            />
                          </>
                        )}
                        <TextField
                          label={t("close.notes")}
                          maxLength={500}
                          value={notes}
                          onChange={(e) => {
                            setNotes(e.target.value);
                            if (!selectedId) setSelectedId(activeItem.handover_id);
                          }}
                        />
                        <FieldError id="asha-cosign-err">{submit.error}</FieldError>
                        <HoldButton
                          label={t("asha.confirm_ration_witness")}
                          icon="check"
                          disabled={submit.busy}
                          onDone={() => {
                            if (!selectedId) {
                              setSelectedId(activeItem.handover_id);
                            }
                            confirmWitness();
                          }}
                        />
                      </section>
                    )}
                  </>
                )}

                {completed.length > 0 && (
                  <>
                    <SectionTitle icon="check">{t("asha.cosign_completed_history")}</SectionTitle>
                    {completed.map((item) => {
                      const names = nameMap.get(item.pseudonym_id);
                      return (
                        <article key={item.handover_id} className="card flex items-center justify-between gap-3 p-3.5">
                          <div className="min-w-0">
                            <p className="font-bold">
                              {names?.child ?? item.pseudonym_id} ({item.pseudonym_id})
                            </p>
                            <p className="text-xs text-muted">
                              {item.handover_id} · {item.item_type.replace(/_/g, " ")}
                            </p>
                          </div>
                          <Tag tone="ok">{t("ration.ack_INDEPENDENT_ASHA_CORROBORATION")}</Tag>
                        </article>
                      );
                    })}
                  </>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
