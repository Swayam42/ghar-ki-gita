const TOKEN_KEY = "gkg_token";
const ELDER_KEY = "gkg_elder";

export function apiBase() {
  return (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function getElderToken() {
  return sessionStorage.getItem(ELDER_KEY);
}

export function setElderToken(token) {
  if (token) sessionStorage.setItem(ELDER_KEY, token);
  else sessionStorage.removeItem(ELDER_KEY);
}

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = options.elder ? getElderToken() : getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData) && typeof options.body !== "string" && !(options.body instanceof Blob) && !(options.body instanceof ArrayBuffer)) {
    headers["Content-Type"] = "application/json";
    options = { ...options, body: JSON.stringify(options.body) };
  }
  const response = await fetch(`${apiBase()}${path}`, { ...options, headers, cache: options.cache || "no-store" });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }
  if (!response.ok) {
    const message = data?.detail || data?.message || "Something went wrong";
    throw new Error(typeof message === "string" ? message : "Something went wrong");
  }
  return data;
}

export async function uploadBlob(url, blob, contentType) {
  const response = await fetch(url, {
    method: "PUT",
    headers: { "Content-Type": contentType || blob.type || "application/octet-stream" },
    body: blob,
  });
  if (!response.ok) throw new Error("Upload failed");
}
