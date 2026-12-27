const BASE = import.meta.env.VITE_API_URL || '';
const key = (role) => `kr_${role}`;

// Farmer and admin sessions are stored separately and never shared.
export function getSession(role) {
  try { return JSON.parse(sessionStorage.getItem(key(role))); } catch { return null; }
}
export const setSession = (role, s) => sessionStorage.setItem(key(role), JSON.stringify(s));
export const clearSession = (role) => sessionStorage.removeItem(key(role));

export async function api(role, path, { method = 'GET', body, file } = {}) {
  const headers = {};
  const s = role && getSession(role);
  if (s) headers.Authorization = `Bearer ${s.token}`;
  let payload;
  if (file) { payload = new FormData(); payload.append('file', file); }
  else if (body) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch(BASE + path, { method, headers, body: payload }); }
  catch { throw new Error('Cannot reach the server. Is the backend running?'); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && s) { clearSession(role); window.location.assign(`/${role}/login`); }
    const d = data.detail;
    throw new Error(Array.isArray(d) ? d.map((x) => `${x.loc.at(-1)}: ${x.msg}`).join(', ') : d || `Request failed (${res.status})`);
  }
  return data;
}

export function download(name, text, type = 'text/csv') {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['\ufeff' + text], { type }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}

// Cells starting with = + - @ are prefixed so spreadsheets do not run them as formulas.
export const toCsv = (rows) => rows.map((r) => r.map((v) => {
  let s = String(v ?? '');
  if (/^[=+\-@]/.test(s) && Number.isNaN(Number(s))) s = `'${s}`;
  return `"${s.replaceAll('"', '""')}"`;
}).join(',')).join('\n');
