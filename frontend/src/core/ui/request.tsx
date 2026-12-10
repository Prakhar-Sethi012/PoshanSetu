import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { errorKey, serverErrorDetail } from "../errors";

export type Loaded<T> =
  | { state: "loading" }
  | { state: "error"; key: string; message?: string | null }
  | { state: "ok"; data: T };

/** Loads once per `key`; an answer that arrives after the key changed is ignored. */
export function useLoad<T>(key: string, load: () => Promise<T>): [Loaded<T>, () => void] {
  const [result, setResult] = useState<Loaded<T>>({ state: "loading" });
  const [tick, setTick] = useState(0);
  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    let live = true;
    setResult({ state: "loading" });
    loadRef.current().then(
      (data) => live && setResult({ state: "ok", data }),
      (error: unknown) =>
        live &&
        setResult({
          state: "error",
          key: errorKey(error),
          message: serverErrorDetail(error),
        }),
    );
    return () => {
      live = false;
    };
  }, [key, tick]);

  const reload = useCallback(() => setTick((value) => value + 1), []);
  return [result, reload];
}

export function LoadView<T>({
  result,
  reload,
  children,
}: {
  result: Loaded<T>;
  reload: () => void;
  children: (data: T) => ReactNode;
}) {
  const { t } = useTranslation(["common", "errors"]);
  if (result.state === "loading") {
    return (
      <div role="status" className="flex flex-col gap-3">
        <span className="sr-only">{t("ui.loading")}</span>
        <div className="skeleton h-20" />
        <div className="skeleton h-20 opacity-80" />
        <div className="skeleton h-20 opacity-60" />
      </div>
    );
  }
  if (result.state === "error") {
    return (
      <div role="alert" className="card flex flex-col gap-3 p-4">
        <p className="font-semibold text-danger">{result.message ?? t(result.key, { ns: "errors" })}</p>
        <button type="button" className="btn-outline" onClick={reload}>
          {t("ui.retry")}
        </button>
      </div>
    );
  }
  return <>{children(result.data)}</>;
}

/** Runs one request at a time and keeps the error text key. */
export function useSubmit() {
  const { t } = useTranslation(["common", "errors"]);
  const [busy, setBusy] = useState(false);
  const [key, setKey] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const running = useRef(false);

  const run = useCallback(async (action: () => Promise<void>) => {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setKey(null);
    setMessage(null);
    try {
      await action();
    } catch (error) {
      const detail = serverErrorDetail(error);
      if (detail) {
        setMessage(detail);
      } else {
        setKey(errorKey(error));
      }
    } finally {
      running.current = false;
      setBusy(false);
    }
  }, []);

  const setErrorKey = useCallback((next: string | null) => {
    setMessage(null);
    setKey(next);
  }, []);

  return {
    busy,
    run,
    error: message ?? (key ? t(key, { ns: "errors" }) : null),
    setErrorKey,
  };
}
