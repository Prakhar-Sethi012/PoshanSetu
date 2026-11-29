import { ApiError } from "../api/client";

/** Maps a failed request to a key in errors.json. */
export function errorKey(error: unknown): string {
  if (!(error instanceof ApiError)) return "no_server";
  if (error.status === 403) return "unauthorized";
  // The Vite proxy answers 500 with no JSON when the backend is not running.
  if (error.status >= 502 || (error.status === 500 && error.detail === "")) return "no_server";
  return "generic";
}
