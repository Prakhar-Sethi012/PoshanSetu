import { useEffect, useId, useRef, useState, type PointerEvent } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../api/client";
import { Icon } from "./Icon";

/** Draws a signature; gives back PNG base64 without the data-URL prefix, or null when empty. */
export function SignaturePad({ onChange }: { onChange: (value: string | null) => void }) {
  const { t } = useTranslation("common");
  const canvas = useRef<HTMLCanvasElement>(null);
  const drawing = useRef(false);
  const [empty, setEmpty] = useState(true);

  const point = (event: PointerEvent<HTMLCanvasElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    return {
      x: ((event.clientX - box.left) / box.width) * event.currentTarget.width,
      y: ((event.clientY - box.top) / box.height) * event.currentTarget.height,
    };
  };

  const start = (event: PointerEvent<HTMLCanvasElement>) => {
    const context = event.currentTarget.getContext("2d");
    if (!context) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drawing.current = true;
    const { x, y } = point(event);
    context.lineWidth = 3;
    context.lineCap = "round";
    context.strokeStyle = "#111827";
    context.beginPath();
    context.moveTo(x, y);
  };

  const move = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    const { x, y } = point(event);
    const context = event.currentTarget.getContext("2d");
    context?.lineTo(x, y);
    context?.stroke();
    setEmpty(false);
  };

  const stop = () => {
    if (!drawing.current) return;
    drawing.current = false;
    if (!empty) onChange(canvas.current?.toDataURL("image/png").split(",")[1] ?? null);
  };

  const clear = () => {
    const el = canvas.current;
    el?.getContext("2d")?.clearRect(0, 0, el.width, el.height);
    setEmpty(true);
    onChange(null);
  };

  return (
    <div>
      <div className="relative">
        <canvas
          ref={canvas}
          width={600}
          height={240}
          aria-label={t("cap.sign")}
          className="h-36 w-full touch-none rounded-xl border-2 border-dashed border-muted bg-white"
          onPointerDown={start}
          onPointerMove={move}
          onPointerUp={stop}
          onPointerCancel={stop}
        />
        {empty && (
          <span className="pointer-events-none absolute inset-0 flex items-center justify-center text-gray-600">
            {t("cap.sign")}
          </span>
        )}
      </div>
      {!empty && (
        <button type="button" className="tap font-semibold underline" onClick={clear}>
          {t("cap.clear")}
        </button>
      )}
    </div>
  );
}

const SAMPLE = { C: "PS:C:PS-GDC-104A2B:AWC-GDC-001:CAFEBABE", B: "PS:B:BTH-GDC-2611-01:THR_ENERGIZED_MIX:2706:DEADBEEF", R: "PS:R:CASE-GDC-001:PS-GDC-104A2B:A1B2C3D4" };

/** Camera scanner with a typed fallback, because many phones block or lack a camera. */
export function QrInput({
  label,
  kind,
  value,
  onChange,
}: {
  label: string;
  kind: "C" | "B" | "R";
  value: string;
  onChange: (value: string) => void;
}) {
  const { t } = useTranslation("common");
  const regionId = `qr-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const [mode, setMode] = useState<"idle" | "camera" | "type">("idle");
  const [blocked, setBlocked] = useState(false);
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;

  useEffect(() => {
    if (mode !== "camera") return;
    let live = true;
    let stopCamera: () => Promise<void> = () => Promise.resolve();
    void (async () => {
      try {
        const { Html5Qrcode } = await import("html5-qrcode");
        if (!live) return;
        const scanner = new Html5Qrcode(regionId);
        let scanned = false;
        const started = scanner.start(
          { facingMode: "environment" },
          { fps: 8, qrbox: 200 },
          (text) => {
            if (scanned || !live) return;
            scanned = true;
            onChangeRef.current(text);
            setMode("idle");
          },
          () => undefined,
        );
        stopCamera = async () => {
          await started.catch(() => undefined);
          await scanner.stop().catch(() => undefined);
        };
        await started;
      } catch {
        if (!live) return;
        setBlocked(true);
        setMode("type");
      }
    })();
    return () => {
      live = false;
      void stopCamera();
    };
  }, [mode, regionId]);

  return (
    <section className="card flex flex-col gap-3 p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-bold">{label}</h2>
        {value && (
          <span className="flex items-center gap-1 font-semibold text-ok">
            <Icon name="check" size={20} />
            {t("cap.scanned")}
          </span>
        )}
      </div>
      {mode === "camera" && <div id={regionId} className="overflow-hidden rounded-xl bg-black" />}
      {blocked && <p className="text-sm text-muted">{t("cap.no_camera")}</p>}
      {mode === "type" && (
        <input
          className="field"
          aria-label={label}
          autoComplete="off"
          autoCapitalize="characters"
          value={value}
          onChange={(event) => onChange(event.target.value.trim())}
        />
      )}
      <div className="grid grid-cols-2 gap-2">
        <button
          type="button"
          className="btn-outline"
          onClick={() => setMode(mode === "camera" ? "idle" : "camera")}
        >
          <Icon name="camera" size={20} />
          {t(mode === "camera" ? "ui.close" : "cap.scan")}
        </button>
        <button type="button" className="btn-outline" onClick={() => setMode("type")}>
          {t("cap.type")}
        </button>
      </div>
      {apiClient.getMode() === "mock" && !value && (
        <button type="button" className="tap font-semibold underline" onClick={() => onChange(SAMPLE[kind])}>
          {t("cap.sample")}
        </button>
      )}
    </section>
  );
}

/** Draws a real QR code for the given text. */
export function QrImage({ text, alt }: { text: string; alt: string }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    let live = true;
    void import("qrcode")
      .then(({ default: QRCode }) => QRCode.toDataURL(text, { width: 440, margin: 2 }))
      .then((url) => live && setSrc(url));
    return () => {
      live = false;
    };
  }, [text]);
  return src ? (
    <img src={src} alt={alt} className="mx-auto h-56 w-56 rounded-xl border border-line bg-white" />
  ) : (
    <div className="mx-auto h-56 w-56 rounded-xl border border-line bg-white" />
  );
}

/** One-page PDF. jsPDF's built-in fonts have Latin letters only, so the text stays in English. */
export async function downloadQrPdf(fileName: string, title: string, lines: string[], qrText: string) {
  const [{ jsPDF }, { default: QRCode }] = await Promise.all([import("jspdf"), import("qrcode")]);
  const image = await QRCode.toDataURL(qrText, { width: 600, margin: 2 });
  const pdf = new jsPDF({ format: "a6", unit: "mm" });
  pdf.setFontSize(16);
  pdf.text(title, 52, 16, { align: "center" });
  pdf.addImage(image, "PNG", 22, 22, 60, 60);
  pdf.setFontSize(11);
  lines.forEach((line, index) => pdf.text(line, 52, 94 + index * 8, { align: "center" }));
  pdf.save(fileName);
}

/** Resolves true only once the phone really started speaking. */
/** Phones load their voice list late, so wait for it briefly. */
function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  const now = window.speechSynthesis.getVoices();
  if (now.length > 0) return Promise.resolve(now);
  return new Promise((resolve) => {
    const done = () => resolve(window.speechSynthesis.getVoices());
    window.speechSynthesis.addEventListener("voiceschanged", done, { once: true });
    window.setTimeout(done, 1500);
  });
}

/** A voice for the language; Marathi can be read by a Hindi voice (same script). */
function pickVoice(voices: SpeechSynthesisVoice[], language: string): SpeechSynthesisVoice | null {
  const find = (code: string) => voices.find((item) => item.lang.toLowerCase().replace("_", "-").startsWith(code));
  return find(language) ?? (language === "mr" ? find("hi") : undefined) ?? null;
}

export async function speak(text: string, language: string): Promise<boolean> {
  if (!("speechSynthesis" in window)) return false;
  const chosen = pickVoice(await loadVoices(), language);
  // Without a matching voice the phone would read the words in an English voice.
  if (!chosen) return false;
  return new Promise((resolve) => {
    const voice = new SpeechSynthesisUtterance(text);
    voice.voice = chosen;
    voice.lang = chosen.lang;
    voice.onstart = () => resolve(true);
    voice.onerror = () => resolve(false);
    window.setTimeout(() => resolve(false), 3000);
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(voice);
  });
}
