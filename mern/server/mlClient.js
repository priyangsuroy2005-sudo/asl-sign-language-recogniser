// Small helper for calling the Python recognition service (src/ml_service.py).
import { ML_URL } from "./config.js";

export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export async function ml(method, path, body) {
  let res;
  try {
    res = await fetch(`${ML_URL}${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(15000),
    });
  } catch {
    throw new HttpError(503, "Recognition service is not running. Start it with: python src/ml_service.py");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new HttpError(res.status, data.detail || `Recognition service error (${res.status})`);
  return data;
}

// Express 4 does not catch errors thrown in async route handlers; this passes them to the error handler.
export const asyncHandler = (fn) => (req, res, next) => fn(req, res, next).catch(next);
