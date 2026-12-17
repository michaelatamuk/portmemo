export class ApiError extends Error {
  code: string;
  details: Record<string, unknown>;
  status: number;

  constructor(message: string, code = "error", status = 0, details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

interface ErrorBody {
  error?: { code?: string; message?: string; details?: Record<string, unknown> };
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const isWrite = !["GET", "HEAD"].includes(method);
  const headers: Record<string, string> = {};
  // Writes always declare JSON + the client header, even when the body is empty (DELETE, action POSTs).
  if (isWrite || options.body !== undefined) headers["Content-Type"] = "application/json";
  if (isWrite) headers["X-Portmemo-Client"] = "web";
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ApiError("Portmemo server is not reachable. Check that `portmemo serve` is running.", "network_error", 0);
  }
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    const body = (payload ?? {}) as ErrorBody;
    throw new ApiError(
      body.error?.message ?? `Request failed (${response.status})`,
      body.error?.code ?? "error",
      response.status,
      body.error?.details ?? {},
    );
  }
  return payload as T;
}

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  return "Something went wrong";
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

export function downloadText(filename: string, text: string, mediaType = "text/plain;charset=utf-8"): void {
  const blob = new Blob([text], { type: mediaType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}
