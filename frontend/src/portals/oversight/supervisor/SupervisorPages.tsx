import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type {
  CaseListResponse,
  HandoverKpiResponse,
  HandoverListResponse,
  HandoverStatus,
  IngestionReceipt,
  PhcInboxResponse,
  QrBatchSignResponse,
  QualityScoreRow,
  SplinkQueueItem,
  SplinkQueueResponse,
  SplinkRunResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { downloadQrPdf, QrImage } from "../../../core/ui/capture";
import { AskBox, Choices, Notice, Row, Tag, TextField, type Tone } from "../../../core/ui/forms";
import infantArt from "../../../assets/art/cat-infant.jpg";
import lactatingArt from "../../../assets/art/cat-lactating.jpg";
import pregnantArt from "../../../assets/art/cat-pregnant.jpg";
import preschoolArt from "../../../assets/art/cat-preschool.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";
import beneficiaryArt from "../../../assets/art/role-beneficiary.jpg";
import supervisorArt from "../../../assets/art/role-supervisor.jpg";
import workerArt from "../../../assets/art/role-worker.jpg";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, OnlinePill, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../../frontline/ChildPages";
import { matchesTab } from "../../frontline/people";
import { visitIn } from "./supervisorStore";
import { RecordBadges } from "../../frontline/RationPages";
import { expiryCode, OfficerScreen, Tile } from "../shared";

const WEAK_SCORE = 70;

/** The supervisor's main jobs as big picture tiles, laid out like the worker's home page. */
type Tile = { to: string; icon: IconName; key: string; art: string; count?: "urgent" | "weak" | "same" };

/** The supervisor's tools, grouped by what they are about. */
const SUP_GROUPS: Array<{ key: string; icon: IconName; tiles: Tile[] }> = [
  {
    key: "supgroup.children",
    icon: "people",
    tiles: [
      { to: "/inbox", icon: "warning", key: "inbox.title", art: infantArt, count: "urgent" },
      { to: "/same-child", icon: "people", key: "same.title", art: preschoolArt, count: "same" },
      { to: "/quality", icon: "scale", key: "quality.title", art: toddlerArt, count: "weak" },
    ],
  },
  {
    key: "supgroup.centres",
    icon: "home",
    tiles: [
      { to: "/centre-report", icon: "calendar", key: "creport.title", art: workerArt },
      { to: "/centre-compare", icon: "list", key: "compare.title", art: beneficiaryArt },
      { to: "/stock", icon: "box", key: "stock.title", art: pregnantArt },
    ],
  },
  {
    key: "supgroup.records",
    icon: "cloud",
    tiles: [
      { to: "/ration-report", icon: "box", key: "report.title", art: lactatingArt },
      { to: "/upload", icon: "cloud", key: "upload.title", art: supervisorArt },
    ],
  },
];

export function SupervisorHome() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const [result, reload] = useLoad(principal.user_id, async () => {
    const [inbox, scores, same, cases, kpi] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
      apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
    ]);
    return { inbox, scores, same, cases, kpi };
  });
  return (
    <Screen nav>
      <Header
        title={t("app_name")}
        subtitle={principal.sector_id ? t("sup.sector", { id: principal.sector_id }) : t("roles.SUPERVISOR")}
        beside={<OnlinePill />}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ scores, same, cases, kpi }) => {
            const now = Date.now();
            // Every open express-lane case in the sector.
            const emergency = cases.items.filter((item) => item.is_express_lane && matchesTab(item, "all"));
            const overdue = cases.items.filter(
              (item) => matchesTab(item, "all") && item.sla_due_at && new Date(item.sla_due_at).getTime() < now,
            ).length;
            const centres = new Set(cases.items.map((item) => item.awc_id));
            const month = new Date().toISOString().slice(0, 7);
            const notVisited = [...centres].filter((awc) => !visitIn(awc, month)).length;
            const counts = { urgent: emergency.length, weak: scores.filter(isWeak).length, same: same.total };
            return (
              <>
                <SectionTitle icon="calendar">{t("sup.today")}</SectionTitle>
                <div className="grid grid-cols-2 gap-2">
                  <Glance to="/inbox" icon="warning" value={counts.urgent} label={t("glance.emergency")} tone="danger" />
                  <Glance to="/inbox" icon="calendar" value={overdue} label={t("glance.overdue")} tone={overdue ? "danger" : "ok"} />
                  <Glance to="/ration-report" icon="box" value={kpi.pending_ack} label={t("glance.waiting")} tone="warn" />
                  <Glance to="/ration-report" icon="close" value={kpi.disputed} label={t("glance.not_received")} tone={kpi.disputed ? "danger" : "ok"} />
                  <Glance to="/centre-report" icon="home" value={notVisited} label={t("glance.not_visited")} tone={notVisited ? "warn" : "ok"} />
                  <Glance to="/quality" icon="scale" value={counts.weak} label={t("sup.weak")} tone={counts.weak ? "warn" : "ok"} />
                </div>

                {SUP_GROUPS.map((group) => (
                  <section key={group.key} className="flex flex-col gap-3">
                    <SectionTitle icon={group.icon}>{t(group.key)}</SectionTitle>
                    <nav aria-label={t(group.key)} className="grid grid-cols-3 gap-3">
                      {group.tiles.map((item) => {
                        const badge = item.count ? counts[item.count] : 0;
                        return (
                          <Link
                            key={item.to}
                            to={item.to}
                            className="card relative flex min-h-[124px] flex-col items-center justify-center gap-2 p-2 text-center font-bold leading-tight transition-transform active:scale-95"
                          >
                            <img src={item.art} alt="" className="h-14 w-14 rounded-full bg-white object-cover" />
                            <span className="absolute right-2 top-2 flex h-7 w-7 items-center justify-center rounded-full bg-brand text-white">
                              <Icon name={item.icon} size={16} />
                            </span>
                            {badge > 0 && (
                              <span className="absolute left-2 top-2 min-w-[26px] rounded-full bg-coral px-2 py-0.5 text-sm font-bold text-white">
                                {badge}
                              </span>
                            )}
                            <span className="break-words text-sm">{t(item.key)}</span>
                          </Link>
                        );
                      })}
                    </nav>
                  </section>
                ))}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

/** One "today" number that opens the page behind it. */
function Glance({
  to,
  icon,
  value,
  label,
  tone,
}: {
  to: string;
  icon: IconName;
  value: number;
  label: string;
  tone: "ok" | "warn" | "danger";
}) {
  const colour = tone === "danger" ? "text-danger" : tone === "warn" ? "text-warn" : "text-ok";
  return (
    <Link to={to} className="card flex min-h-[72px] items-center gap-3 p-3">
      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-soft ${colour}`}>
        <Icon name={icon} size={20} />
      </span>
      <span className="min-w-0 flex-1">
        <span className={`block text-2xl font-bold leading-none ${colour}`}>{value}</span>
        <span className="block text-sm leading-tight">{label}</span>
      </span>
    </Link>
  );
}

function isWeak(row: QualityScoreRow): boolean {
  return row.quality_score < WEAK_SCORE || row.scale_drift_alert || row.digit_heaping_alert;
}

export function QualityPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const [only, setOnly] = useState<"all" | "weak">("all");
  const [open, setOpen] = useState<string | null>(null);
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
  );
  return (
    <OfficerScreen title={t("quality.title")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {(rows) => {
          const shown = rows
            .filter((row) => only === "all" || isWeak(row))
            .sort((a, b) => a.quality_score - b.quality_score);
          return (
            <>
              <SectionTitle icon="scale">{t("quality.sub")}</SectionTitle>
              <Choices
                label={t("quality.show")}
                value={only}
                options={[
                  { value: "all", label: t("work.tab_all") },
                  { value: "weak", label: t("sup.weak") },
                ]}
                onChange={setOnly}
              />
              {shown.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
              {shown.map((row) => (
                <article key={row.awc_id} className="card p-4">
                  <button
                    type="button"
                    className="flex min-h-[52px] w-full items-center gap-3 text-left"
                    aria-expanded={open === row.awc_id}
                    onClick={() => setOpen(open === row.awc_id ? null : row.awc_id)}
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{row.awc_id}</span>
                      <span className="mt-1 flex flex-wrap gap-2">
                        {row.scale_drift_alert && <Tag tone="danger">{t("quality.scale")}</Tag>}
                        {row.digit_heaping_alert && <Tag tone="warn">{t("quality.round")}</Tag>}
                        {!isWeak(row) && <Tag tone="ok">{t("quality.good")}</Tag>}
                      </span>
                    </span>
                    <span
                      className={`text-2xl font-bold ${row.quality_score < WEAK_SCORE ? "text-danger" : "text-ok"}`}
                    >
                      {Math.round(row.quality_score)}
                    </span>
                    <Icon name="down" size={20} />
                  </button>
                  {open === row.awc_id && (
                    <div className="mt-2 border-t border-line">
                      <Row label={t("quality.measured30")} value={row.trailing_30d_count} />
                      <Row label={t("quality.right")} value={`${row.valid_rate_pct}%`} />
                      <Row label={t("quality.rounded")} value={`${row.digit_heaping_pct}%`} />
                      <Row label={t("quality.copied")} value={`${row.copy_paste_rate_pct}%`} />
                      <Row label={t("person.date")} value={dateText(row.computed_date)} />
                    </div>
                  )}
                </article>
              ))}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

const isNamed = (item: SplinkQueueItem) => item.view === "supervisor";

export function SameChildPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const submit = useSubmit();
  const [asking, setAsking] = useState(false);
  const [run, setRun] = useState<SplinkRunResponse | null>(null);
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
  );

  const find = () =>
    submit.run(async () => {
      setRun(await apiClient.post<SplinkRunResponse>("/api/v1/splink/run", { include_mother_child: true }));
      setAsking(false);
      reload();
    });

  return (
    <OfficerScreen title={t("same.title")} backTo="/home">
      <div className="flex items-center justify-between gap-2">
        <p className="text-muted">{t("same.sub")}</p>
      </div>
      {run && (
        <Notice tone="ok" icon="check">
          <p>{t("same.joined", { count: run.auto_merged_count })}</p>
          <p>{t("same.to_check", { count: run.queued_for_review_count })}</p>
        </Notice>
      )}
      <LoadView result={result} reload={reload}>
        {(data) => {
          const waiting = data.items.filter((item) => item.status === "PENDING");
          if (waiting.length === 0) return <Empty>{t("same.none")}</Empty>;
          return waiting.map((item) => (
            <Link
              key={item.review_id}
              to={`/same-child/${encodeURIComponent(item.review_id)}`}
              className="card flex min-h-[72px] items-center gap-3 px-4 py-2"
            >
              <span className="min-w-0 flex-1 break-words font-bold">
                {item.view === "supervisor" && item.left_child_name
                  ? item.left_child_name
                  : item.left_pseudonym_id}
                <span className="block text-sm font-normal text-muted">
                  {item.left_pseudonym_id} · {item.right_pseudonym_id}
                </span>
              </span>
              <Tag tone="warn">{Math.round(item.match_probability * 100)}%</Tag>
              <Icon name="right" size={20} />
            </Link>
          ));
        }}
      </LoadView>
      <FieldError id="same-error">{submit.error}</FieldError>
      {asking ? (
        <AskBox
          text={t("same.find_ask")}
          yes={t("same.find")}
          busy={submit.busy}
          onYes={() => void find()}
          onNo={() => setAsking(false)}
        />
      ) : (
        <button type="button" className="btn-outline" onClick={() => setAsking(true)}>
          {t("same.find")}
        </button>
      )}
    </OfficerScreen>
  );
}

export function SameChildCheckPage() {
  const { t } = useTranslation("common");
  const { reviewId = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const [keep, setKeep] = useState<string | null>(null);
  const [asking, setAsking] = useState<"CONFIRMED_MERGE" | "KEPT_SEPARATE" | null>(null);
  const [result, reload] = useLoad(reviewId, () =>
    apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
  );

  const decide = (decision: "CONFIRMED_MERGE" | "KEPT_SEPARATE") =>
    submit
      .run(async () => {
        await apiClient.post(`/api/v1/splink/${encodeURIComponent(reviewId)}/resolve`, {
          decision,
          canonical_pseudonym_id: decision === "CONFIRMED_MERGE" ? keep : null,
        });
        toast(t(decision === "CONFIRMED_MERGE" ? "same.done_joined" : "same.done_separate"));
        navigate("/same-child", { replace: true });
      })
      .then(() => setAsking(null));

  return (
    <OfficerScreen title={t("same.check")} backTo="/same-child">
      <LoadView result={result} reload={reload}>
        {(data) => {
          const item = data.items.find((entry) => entry.review_id === reviewId);
          if (!item || item.status !== "PENDING") return <Empty>{t("same.gone")}</Empty>;
          return (
            <>
              <SectionTitle>
                {t("same.alike", { percent: Math.round(item.match_probability * 100) })}
              </SectionTitle>
              <RecordCard item={item} side="left" keep={keep} onKeep={setKeep} />
              <RecordCard item={item} side="right" keep={keep} onKeep={setKeep} />
              {!isNamed(item) && <p className="text-muted">{t("same.no_names")}</p>}
              <FieldError id="decide-error">{submit.error}</FieldError>
              {asking ? (
                <AskBox
                  text={t(asking === "CONFIRMED_MERGE" ? "same.join_ask" : "same.separate_ask")}
                  yes={t(asking === "CONFIRMED_MERGE" ? "same.join" : "same.separate")}
                  busy={submit.busy}
                  onYes={() => void decide(asking)}
                  onNo={() => setAsking(null)}
                />
              ) : (
                <>
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() =>
                      keep ? setAsking("CONFIRMED_MERGE") : submit.setErrorKey("choose_record")
                    }
                  >
                    {t("same.join")}
                  </button>
                  <button type="button" className="btn-outline" onClick={() => setAsking("KEPT_SEPARATE")}>
                    {t("same.separate")}
                  </button>
                </>
              )}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

function RecordCard({
  item,
  side,
  keep,
  onKeep,
}: {
  item: SplinkQueueItem;
  side: "left" | "right";
  keep: string | null;
  onKeep: (id: string) => void;
}) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const id = item[`${side}_pseudonym_id`];
  return (
    <label
      className={`flex items-start gap-3 rounded-2xl border-2 bg-card p-4 ${
        keep === id ? "border-brand-dark" : "border-line"
      }`}
    >
      <input
        type="radio"
        name="keep"
        className="mt-1 h-6 w-6 accent-[var(--brand-dark)]"
        checked={keep === id}
        onChange={() => onKeep(id)}
      />
      <span className="min-w-0 flex-1">
        <span className="block font-bold">{t("same.keep")}</span>
        <span className="block break-words text-sm text-muted">{id}</span>
        {item.view === "supervisor" && (
          <>
            <Row label={t("add.child_name")} value={item[`${side}_child_name`] ?? "—"} />
            <Row label={t("add.mother_name")} value={item[`${side}_mother_name`] ?? "—"} />
            <Row label={t("add.dob")} value={dateText(item[`${side}_dob`])} />
          </>
        )}
      </span>
    </label>
  );
}

const MAX_UPLOAD = 10 * 1024 * 1024;

export function UploadPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const submit = useSubmit();
  const [file, setFile] = useState<File | null>(null);
  const [receipt, setReceipt] = useState<IngestionReceipt | null>(null);
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<IngestionReceipt[]>("/api/v1/ingest/batches"),
  );

  const send = () => {
    if (!file) return submit.setErrorKey("choose_file");
    if (!/\.(csv|xlsx)$/i.test(file.name) || file.size === 0) return submit.setErrorKey("file_type");
    if (file.size > MAX_UPLOAD) return submit.setErrorKey("file_big");
    void submit.run(async () => {
      const form = new FormData();
      form.append("file", file);
      setReceipt(await apiClient.uploadFormData<IngestionReceipt>("/api/v1/ingest/poshan-csv", form));
      setFile(null);
      reload();
    });
  };

  return (
    <OfficerScreen title={t("upload.title")} backTo="/home">
      <section className="card flex flex-col gap-3 p-4">
        <p>{t("upload.sub")}</p>
        <label className="flex min-h-[96px] cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-muted p-3 text-center font-semibold focus-within:border-brand-dark">
          <Icon name="cloud" size={32} />
          <span className="max-w-full break-words">{file?.name ?? t("upload.choose")}</span>
          <input
            type="file"
            accept=".csv,.xlsx"
            className="sr-only"
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null);
              setReceipt(null);
              submit.setErrorKey(null);
              // The same file must be choosable again after an error.
              event.target.value = "";
            }}
          />
        </label>
        <FieldError id="upload-error">{submit.error}</FieldError>
        <button type="button" className="btn-primary" disabled={submit.busy} onClick={send}>
          {t(submit.busy ? "ui.loading" : "upload.send")}
        </button>
      </section>
      {receipt && (
        <section className="card p-4" role="status">
          <SectionTitle icon="check">{t("result.title")}</SectionTitle>
          <Row label={t("upload.rows")} value={receipt.total_rows} />
          <Row label={t("upload.new")} value={receipt.new_rows} />
          <Row label={t("upload.old")} value={receipt.skipped_duplicates} />
          <Row label={t("work.tab_remeasure")} value={receipt.routed_quality_guardian} />
          <Row label={t("work.tab_urgent")} value={receipt.routed_express_lane} />
          <Row label={t("upload.wrong")} value={receipt.row_errors.length} />
          {receipt.row_errors.slice(0, 5).map((row) => (
            <p key={row.row_index} className="text-sm text-danger">
              {t("upload.row", { row: row.row_index })}: {row.error}
            </p>
          ))}
        </section>
      )}
      <SectionTitle icon="cloud">{t("upload.past")}</SectionTitle>
      <LoadView result={result} reload={reload}>
        {(rows) => (
          <>
            {rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
            {rows.slice(0, 10).map((row) => (
              <div key={row.batch_id} className="card flex min-h-[64px] items-center gap-3 px-4">
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-bold">{row.batch_id}</span>
                  <span className="text-sm text-muted">{dateText(row.created_at)}</span>
                </span>
                <span className="font-semibold">{t("upload.count", { count: row.total_rows })}</span>
              </div>
            ))}
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

const ID = /^[A-Za-z0-9_.:-]{3,64}$/;

export function PacketQrPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();
  const submit = useSubmit();
  const [centre, setCentre] = useState(principal.awc_id ?? "");
  const [item, setItem] = useState("THR_ENERGIZED_MIX");
  const [month, setMonth] = useState("");
  const [qr, setQr] = useState<QrBatchSignResponse | null>(null);

  const make = () => {
    const expiry = expiryCode(month, new Date());
    if (!ID.test(centre.trim())) return submit.setErrorKey("centre");
    if (!ID.test(item.trim())) return submit.setErrorKey("item");
    if (!expiry) return submit.setErrorKey("expiry");
    void submit.run(async () => {
      setQr(
        await apiClient.post<QrBatchSignResponse>("/api/v1/qr/sign-batch", {
          awc_id: centre.trim(),
          item_type: item.trim(),
          exp_yymm: expiry,
        }),
      );
    });
  };

  return (
    <OfficerScreen title={t("packet.title")} backTo="/home">
      {qr ? (
        <>
          <section className="card flex flex-col items-center gap-3 p-5 text-center">
            <QrImage text={qr.qr_payload} alt={t("packet.title")} />
            <div className="w-full">
              <Row label={t("packet.number")} value={qr.batch_id} />
              <Row label={t("ack.centre")} value={qr.awc_id} />
              <Row label={t("ack.item")} value={qr.item_type.replace(/_/g, " ")} />
              <Row label={t("packet.expiry")} value={`${qr.exp_yymm.slice(2)}/20${qr.exp_yymm.slice(0, 2)}`} />
            </div>
          </section>
          <button
            type="button"
            className="btn-primary"
            onClick={() =>
              void downloadQrPdf(
                `${qr.batch_id}.pdf`,
                "PoshanSetu Packet",
                [qr.batch_id, qr.awc_id, qr.item_type],
                qr.qr_payload,
              ).catch(() => toast(t("card.failed")))
            }
          >
            <Icon name="download" />
            {t("card.download")}
          </button>
          <button type="button" className="btn-outline" onClick={() => setQr(null)}>
            {t("packet.another")}
          </button>
        </>
      ) : (
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("packet.centre")}
            autoCapitalize="characters"
            value={centre}
            maxLength={64}
            onChange={(event) => setCentre(event.target.value)}
          />
          <TextField
            label={t("ack.item")}
            value={item}
            maxLength={64}
            onChange={(event) => setItem(event.target.value)}
          />
          <TextField
            label={t("packet.expiry")}
            type="month"
            placeholder="2027-06"
            value={month}
            onChange={(event) => setMonth(event.target.value)}
          />
          <FieldError id="packet-error">{submit.error}</FieldError>
          <button type="button" className="btn-primary" disabled={submit.busy} onClick={make}>
            {t(submit.busy ? "ui.loading" : "packet.make")}
          </button>
        </section>
      )}
    </OfficerScreen>
  );
}

const STATUS_TONE: Record<HandoverStatus, Tone> = {
  PENDING_BENEFICIARY_ACK: "warn",
  PENDING_SYNC: "grey",
  VERIFIED_COMPLETED: "ok",
  FALLBACK_COMPLETED: "ok",
  FLAGGED_FOR_REVIEW: "danger",
  REJECTED: "danger",
  VERIFIED_BY_ASHA_COSIGN: "ok",
  DISPUTED: "danger",
  EXPIRED_UNCONFIRMED: "grey",
};

export function RationReportPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const [status, setStatus] = useState<HandoverStatus | "">("");
  const [kpi, reloadKpi] = useLoad(user_id, () =>
    apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
  );
  const [list, reloadList] = useLoad(`${user_id}:${status}`, () =>
    apiClient.get<HandoverListResponse>(`/api/v1/handovers?limit=50${status ? `&status=${status}` : ""}`),
  );

  const tile = (content: ReactNode, value: HandoverStatus) => (
    <button
      type="button"
      aria-pressed={status === value}
      className={`rounded-2xl ${status === value ? "ring-2 ring-[var(--brand-dark)]" : ""}`}
      onClick={() => setStatus(status === value ? "" : value)}
    >
      {content}
    </button>
  );

  return (
    <OfficerScreen title={t("report.title")} backTo="/home">
      <LoadView result={kpi} reload={reloadKpi}>
        {(data) => (
          <>
            {data.no_qr_anomaly_alert && (
              <Notice tone="danger" icon="warning">
                {t("ration.no_qr_anomaly")}
              </Notice>
            )}
            <div className="grid grid-cols-2 gap-2">
              <Tile value={data.verified_deliveries} label={t("work.verified")} tone="ok" />
              {tile(
                <Tile value={data.pending_ack} label={t("work.waiting")} tone="warn" />,
                "PENDING_BENEFICIARY_ACK",
              )}
              {tile(<Tile value={data.disputed} label={t("ration.DISPUTED")} tone="danger" />, "DISPUTED")}
              {tile(
                <Tile value={data.expired_unconfirmed} label={t("ration.EXPIRED_UNCONFIRMED")} />,
                "EXPIRED_UNCONFIRMED",
              )}
            </div>
            <div className="grid grid-cols-3 gap-2">
              {tile(
                <Tile value={data.flagged_for_review_count ?? 0} label={t("ration.FLAGGED_FOR_REVIEW")} tone="danger" />,
                "FLAGGED_FOR_REVIEW",
              )}
              {tile(
                <Tile value={data.fallback_completed_count ?? 0} label={t("ration.FALLBACK_COMPLETED")} tone="ok" />,
                "FALLBACK_COMPLETED",
              )}
              <Tile value={data.low_assurance_canvas_count ?? 0} label={t("ration.low_assurance_short")} tone="warn" />
            </div>
            <p className="text-sm text-muted">
              {t("ration.no_qr_rate")}: {data.no_qr_rate_pct}%
            </p>
            <SectionTitle icon="warning">{t("risk.title")}</SectionTitle>
            {(data.anti_collusion_indicators ?? []).length === 0 ? (
              <Notice tone="ok" icon="check">
                {t("risk.none")}
              </Notice>
            ) : (
              (data.anti_collusion_indicators ?? []).map((item) => (
                <article
                  key={`${item.indicator}:${item.subject_id ?? ""}`}
                  className={`card flex flex-col gap-1 border-l-4 p-3 ${item.severity === "HIGH" ? "border-l-red-700" : "border-l-amber-500"}`}
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="font-bold">{t(`risk.${item.indicator}`)}</span>
                    <Tag tone={item.severity === "HIGH" ? "danger" : "warn"}>{t(`risk.${item.severity}`)}</Tag>
                  </span>
                  {item.subject_id && <span className="break-words text-sm text-muted">{item.subject_id}</span>}
                  <span className="text-sm font-semibold">{t(`risk.act_${item.action}`, { defaultValue: item.action })}</span>
                </article>
              ))
            )}
          </>
        )}
      </LoadView>
      <SectionTitle>{t(status ? `ration.${status}` : "ration.list")}</SectionTitle>
      <LoadView result={list} reload={reloadList}>
        {(data) => (
          <>
            {data.items.length === 0 && <Empty>{t("ration.none")}</Empty>}
            {data.items.map((item) => (
              <div key={item.handover_id} className="card flex min-h-[68px] flex-wrap items-center gap-2 px-4 py-2">
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-bold">{item.awc_id}</span>
                  <span className="text-sm text-muted">
                    {item.pseudonym_id} · {dateText(item.initiated_at)}
                  </span>
                </span>
                {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                <Tag tone={STATUS_TONE[item.status]}>{t(`ration.${item.status}`)}</Tag>
                <span className="basis-full">
                  <RecordBadges item={item} />
                </span>
              </div>
            ))}
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}
