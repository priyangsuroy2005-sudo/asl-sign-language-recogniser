// One helper for every request to the Express server.
// Server errors ({ detail }) become JavaScript errors the pages can show in a toast.
export async function api(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export const formatTime = (iso) => new Date(iso).toLocaleString();
