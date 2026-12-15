import { ApiError } from "../api/client";

/** Returns a human-readable backend validation/scope message when 400/403/422 detail is specific. */
export function serverErrorDetail(error: unknown): string | null {
  if (!(error instanceof ApiError)) return null;
  if (error.status !== 400 && error.status !== 403 && error.status !== 422) return null;
  if (typeof error.detail !== "string") return null;
  const trimmed = error.detail.trim();
  if (!trimmed || trimmed === "Bad Request" || trimmed === "Forbidden" || trimmed === "Unprocessable Entity") return null;
  return trimmed;
}

/** Maps a failed request to a key in errors.json. */
export function errorKey(error: unknown): string {
  if (!(error instanceof ApiError)) return "no_server";
  if (error.status === 403) return "unauthorized";
  if (error.status === 404) return "not_found";
  if (error.status === 400) return "invalid";
  if (error.status === 413) return "file_big";
  if (error.status === 409) return "conflict";
  if (error.status === 422) return "invalid";
  if (error.status === 429) return "too_many";
  // The Vite proxy answers 500 with no JSON when the backend is not running.
  if (error.status >= 502 || (error.status === 500 && error.detail === "")) return "no_server";
  return "generic";
}
