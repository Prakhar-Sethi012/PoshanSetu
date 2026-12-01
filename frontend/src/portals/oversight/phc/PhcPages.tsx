import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type {
  CaseDetail,
  CaseVerifyArrivalResponse,
  MeasurementListResponse,
  PhcInboxItem,
  PhcInboxResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { newEventId } from "../../../core/outbox";
import { QrInput } from "../../../core/ui/capture";
import { AskBox, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../../core/ui/forms";
import { FieldError, MockBadge, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { GrowthTable, useDateText } from "../../frontline/ChildPages";
import { dueState, flagTone, personName } from "../../frontline/people";
import { caseIdFromSlip, dischargeProblem, OfficerScreen, Tile } from "../shared";

export function InboxPage() {
  const { t } = useTranslation("common");
  const { role, user_id } = usePrincipal();
  const [result, reload] = useLoad(user_id, () => apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"));
  return (
    <OfficerScreen title={t("inbox.title")} backTo={role === "PHC_MO" ? undefined : "/home"}>
      <LoadView result={result} reload={reload}>
        {(inbox) => (
          <>
            <div className="flex justify-end">
              <MockBadge />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <Tile value={inbox.express_lane.length} label={t("work.tab_urgent")} tone="danger" />
              <Tile value={inbox.same_day_overflow.length} label={t("inbox.today")} tone="warn" />
              <Tile value={`${inbox.daily_cap_used}/${inbox.daily_cap_limit}`} label={t("inbox.limit")} />
            </div>
            {inbox.batch_triage_active && (
              <Notice tone="warn" icon="warning">
                {t("inbox.batch_on")}
              </Notice>
            )}
            {role === "PHC_MO" && (
              <Link to="/arrival" className="btn-primary">
                {t("arrival.title")}
              </Link>
            )}
            <Group title={t("work.tab_urgent")} items={inbox.express_lane} />
            <Group title={t("inbox.today")} items={inbox.same_day_overflow} />
            <Group title={t("inbox.other")} items={inbox.routine_referrals} />
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

function Group({ title, items }: { title: string; items: PhcInboxItem[] }) {
  const { t } = useTranslation("common");
  const now = new Date();
  return (
    <>
      <SectionTitle>{title}</SectionTitle>
      {items.length === 0 && <p className="card p-4">{t("work.none")}</p>}
      {items.map((item) => {
        const due = dueState(item.sla_due_at, now);
        const hidden = item.status === "REDACTED";
        return (
          <article key={item.case_id} className="card flex flex-col gap-3 p-4">
            <div>
              <p className="break-words text-lg font-bold">{personName(item)}</p>
              {item.mother_name && (
                <p className="text-sm text-muted">{t("person.mother", { name: item.mother_name })}</p>
              )}
              <p className="text-sm text-muted">{item.awc_id}</p>
              <p className="mt-1 flex flex-wrap gap-2">
                {hidden ? (
                  <Tag tone="grey">{t("inbox.no_consent")}</Tag>
                ) : (
                  <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                )}
                {item.acknowledged_at ? (
                  <Tag tone="ok">{t("inbox.seen")}</Tag>
                ) : (
                  due !== "none" &&
                  due !== "later" && <Tag tone="danger">{t(`work.due_${due}`)}</Tag>
                )}
              </p>
            </div>
            <Link to={`/cases/${encodeURIComponent(item.case_id)}`} className="btn-outline">
              {t("work.open")}
            </Link>
          </article>
        );
      })}
    </>
  );
}

const CAN_ADMIT = ["CONFIRMED_CASE", "REFERRED", "ARRIVED_VERIFIED", "IN_FOLLOWUP", "POST_DISCHARGE_FOLLOWUP"];
const CAN_DISCHARGE = ["ARRIVED_VERIFIED", "IN_NRC_CARE"];

function useOfficerCase() {
  const { caseId = "" } = useParams();
  const path = encodeURIComponent(caseId);
  return { caseId, path, api: `/api/v1/cases/${path}` };
}

const names = (item: CaseDetail) => ({
  name: "child_name" in item ? personName(item) : item.pseudonym_id,
  mother: "mother_name" in item ? item.mother_name : null,
});

export function OfficerCasePage() {
  const { t } = useTranslation("common");
  const { path, api } = useOfficerCase();
  const [result, reload] = useLoad(path, async () => {
    const item = await apiClient.get<CaseDetail>(api);
    const growth = await apiClient.get<MeasurementListResponse>(
      `/api/v1/measurements?pseudonym_id=${encodeURIComponent(item.pseudonym_id)}`,
    );
    return { item, growth };
  });
  return (
    <OfficerScreen title={t("case.title")} backTo="/inbox">
      <LoadView result={result} reload={reload}>
        {({ item, growth }) => <OfficerCase key={item.case_id} first={item} growth={growth} api={api} path={path} />}
      </LoadView>
    </OfficerScreen>
  );
}

function OfficerCase({
  first,
  growth,
  api,
  path,
}: {
  first: CaseDetail;
  growth: MeasurementListResponse;
  api: string;
  path: string;
}) {
  const { t } = useTranslation(["common", "errors"]);
  const { role } = usePrincipal();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();
  // Every action answers with the new case, so the page never shows an old status.
  const [item, setItem] = useState(first);
  const [weight, setWeight] = useState("");
  const [bad, setBad] = useState(false);
  const [asking, setAsking] = useState(false);
  const [ackKey] = useState(newEventId);
  const [admitKey] = useState(newEventId);
  const who = names(item);
  const hidden = item.status === "REDACTED";
  const closed = item.status.startsWith("CLOSED_");
  const treats = role === "PHC_MO" || role === "SUPERVISOR";

  const acknowledge = () =>
    submit.run(async () => {
      setItem(await apiClient.post<CaseDetail>(`${api}/acknowledge`, { transition_key: ackKey }));
      toast(t("inbox.seen_done"));
    });

  const askAdmit = () => {
    const kg = readNumber(weight, 0.3, 50);
    const wrong = kg === null || Number.isNaN(kg);
    setBad(wrong);
    setAsking(!wrong);
  };

  const admit = () =>
    submit
      .run(async () => {
        setItem(
          await apiClient.post<CaseDetail>(`${api}/transition`, {
            to_status: "IN_NRC_CARE",
            admission_weight_kg: readNumber(weight, 0.3, 50),
            transition_key: admitKey,
          }),
        );
        toast(t("officer.admitted"));
      })
      .then(() => setAsking(false));

  return (
    <>
      <PersonCard
        name={who.name}
        sub={who.mother ? t("person.mother", { name: who.mother }) : undefined}
        tag={
          hidden ? undefined : (
            <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
          )
        }
        right={<MockBadge />}
      />
      {hidden && (
        <Notice tone="grey" icon="lock">
          {t("officer.hidden")}
        </Notice>
      )}
      <section className="card px-4 py-1">
        {!hidden && <Row label={t("case.status")} value={t(`status.${item.status}`)} />}
        <Row label={t("ack.centre")} value={item.awc_id} />
        <Row label={t("case.due")} value={dateText(item.sla_due_at)} />
        <Row
          label={t("inbox.seen")}
          value={item.acknowledged_at ? dateText(item.acknowledged_at) : t("ui.no")}
        />
        {"admission_weight_kg" in item && item.admission_weight_kg !== null && (
          <Row label={t("officer.admission_kg")} value={item.admission_weight_kg} />
        )}
        {"discharge_weight_kg" in item && item.discharge_weight_kg !== null && (
          <Row label={t("officer.discharge_kg")} value={item.discharge_weight_kg} />
        )}
      </section>
      {!hidden && (
        <section className="card p-4">
          <h2 className="mb-2 font-bold">{t("person.growth")}</h2>
          <GrowthTable items={growth.items.filter((row) => row.pseudonym_id === item.pseudonym_id)} />
        </section>
      )}
      <FieldError id="officer-error">{submit.error}</FieldError>
      {!closed && !item.acknowledged_at && (
        <button type="button" className="btn-primary" disabled={submit.busy} onClick={() => void acknowledge()}>
          {t("inbox.mark_seen")}
        </button>
      )}
      {treats && item.status === "REFERRED" && (
        <Link to={`/arrival?case=${path}`} className="btn-outline">
          {t("arrival.title")}
        </Link>
      )}
      {treats && CAN_ADMIT.includes(item.status) && (
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="font-bold">{t("officer.admit")}</h2>
          <TextField
            label={t("officer.admission_kg")}
            inputMode="decimal"
            value={weight}
            error={bad ? t("number", { ns: "errors" }) : null}
            onChange={(event) => {
              setWeight(event.target.value);
              setAsking(false);
            }}
          />
          {asking ? (
            <AskBox
              text={t("officer.admit_ask")}
              yes={t("officer.admit")}
              busy={submit.busy}
              onYes={() => void admit()}
              onNo={() => setAsking(false)}
            />
          ) : (
            <button type="button" className="btn-outline" onClick={askAdmit}>
              {t("officer.admit")}
            </button>
          )}
        </section>
      )}
      {treats && CAN_DISCHARGE.includes(item.status) && (
        <Link to={`/cases/${path}/discharge`} className="btn-primary">
          {t("officer.discharge")}
        </Link>
      )}
    </>
  );
}

export function ArrivalPage() {
  const { t } = useTranslation("common");
  const [params] = useSearchParams();
  const { role } = usePrincipal();
  const dateText = useDateText();
  const submit = useSubmit();
  const wanted = params.get("case");
  const [slip, setSlip] = useState("");
  const [code, setCode] = useState("");
  const [key] = useState(newEventId);
  const [done, setDone] = useState<CaseVerifyArrivalResponse | null>(null);

  const check = () => {
    const scanned = slip ? caseIdFromSlip(slip) : null;
    const typed = code.trim().toUpperCase();
    if (slip && !scanned) return submit.setErrorKey("slip");
    if (slip && wanted && scanned !== wanted) return submit.setErrorKey("other_slip");
    if (!slip && !/^[0-9A-F]{8}$/.test(typed)) return submit.setErrorKey(wanted ? "slip_code" : "slip");
    const caseId = scanned ?? wanted;
    if (!caseId) return submit.setErrorKey("slip");
    void submit.run(async () => {
      setDone(
        await apiClient.post<CaseVerifyArrivalResponse>(
          `/api/v1/cases/${encodeURIComponent(caseId)}/verify-arrival`,
          { ...(slip ? { qr_payload: slip } : { sig8: typed }), transition_key: key },
        ),
      );
    });
  };

  return (
    <OfficerScreen
      title={t("arrival.title")}
      backTo={wanted ? `/cases/${encodeURIComponent(wanted)}` : role === "PHC_MO" ? "/home" : "/inbox"}
    >
      {done ? (
        <>
          <Notice tone="ok" icon="check">
            <p className="text-lg">{t("arrival.done")}</p>
          </Notice>
          <section className="card px-4 py-1">
            <Row label={t("card.id")} value={done.pseudonym_id} />
            <Row label={t("person.date")} value={dateText(done.arrival_verified_at)} />
            <Row label={t("arrival.hours")} value={done.arrival_latency_hours.toFixed(1)} />
          </section>
          <MockBadge />
          <Link to={`/cases/${encodeURIComponent(done.case_id)}`} className="btn-primary">
            {t("work.open")}
          </Link>
        </>
      ) : (
        <>
          <p className="text-muted">{t("arrival.sub")}</p>
          <QrInput kind="R" label={t("referral.title")} value={slip} onChange={setSlip} />
          {/* The short code alone does not say which case it belongs to. */}
          {wanted && !slip && (
            <section className="card p-4">
              <TextField
                label={t("arrival.code")}
                autoCapitalize="characters"
                maxLength={8}
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
            </section>
          )}
          <FieldError id="arrival-error">{submit.error}</FieldError>
          <button type="button" className="btn-primary" disabled={submit.busy} onClick={check}>
            {t(submit.busy ? "ui.loading" : "arrival.confirm")}
          </button>
        </>
      )}
    </OfficerScreen>
  );
}

export function DischargePage() {
  const { t } = useTranslation("common");
  const { path, api } = useOfficerCase();
  const [result, reload] = useLoad(path, () => apiClient.get<CaseDetail>(api));
  return (
    <OfficerScreen title={t("officer.discharge")} backTo={`/cases/${path}`}>
      <LoadView result={result} reload={reload}>
        {(item) => <DischargeForm key={item.case_id} item={item} api={api} />}
      </LoadView>
    </OfficerScreen>
  );
}

function DischargeForm({ item, api }: { item: CaseDetail; api: string }) {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const known = "admission_weight_kg" in item ? item.admission_weight_kg : null;
  const [admission, setAdmission] = useState(known === null ? "" : String(known));
  const [discharge, setDischarge] = useState("");
  const [target, setTarget] = useState("");
  const [notes, setNotes] = useState("");
  const [bad, setBad] = useState<"admission" | "discharge" | "target" | null>(null);
  const [asking, setAsking] = useState(false);
  const [key] = useState(newEventId);

  const read = (text: string) => readNumber(text, 0.3, 50);
  const check = () => {
    const problem = dischargeProblem(read(admission), read(discharge), read(target));
    setBad(problem);
    setAsking(problem === null);
  };
  const edit = (set: (value: string) => void) => (value: string) => {
    set(value);
    setAsking(false);
  };

  const send = () =>
    submit
      .run(async () => {
        await apiClient.post<CaseDetail>(`${api}/discharge`, {
          admission_weight_kg: read(admission),
          discharge_weight_kg: read(discharge),
          target_weight_kg: read(target),
          notes: notes.trim() || null,
          transition_key: key,
        });
        toast(t("officer.discharged"));
        navigate("/inbox", { replace: true });
      })
      .then(() => setAsking(false));

  const field = (
    name: "admission" | "discharge" | "target",
    value: string,
    set: (value: string) => void,
    hint?: string,
  ) => (
    <TextField
      label={t(`officer.${name}_kg`)}
      inputMode="decimal"
      value={value}
      hint={hint}
      error={bad === name ? t(`weight_${name}`, { ns: "errors" }) : null}
      onChange={(event) => edit(set)(event.target.value)}
    />
  );

  if (!CAN_DISCHARGE.includes(item.status)) {
    return (
      <Notice tone="grey" icon="warning">
        {t("officer.cannot_discharge")}
      </Notice>
    );
  }
  return (
    <>
      <PersonCard name={names(item).name} right={<MockBadge />} />
      <section className="card flex flex-col gap-4 p-4">
        {field("admission", admission, setAdmission)}
        {field("discharge", discharge, setDischarge)}
        {field("target", target, setTarget, t("officer.if_any"))}
        <TextField
          label={t("close.notes")}
          maxLength={1000}
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
        />
      </section>
      <p className="text-muted">{t("officer.visits")}</p>
      <FieldError id="discharge-error">{submit.error}</FieldError>
      {asking ? (
        <AskBox
          text={t("officer.discharge_ask")}
          yes={t("officer.discharge")}
          busy={submit.busy}
          onYes={() => void send()}
          onNo={() => setAsking(false)}
        />
      ) : (
        <button type="button" className="btn-primary" onClick={check}>
          {t("officer.discharge")}
        </button>
      )}
    </>
  );
}
