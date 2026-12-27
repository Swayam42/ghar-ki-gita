import { api, setToken } from "./api";

let clientPromise = null;
let configPromise = null;

const FALLBACK_CONFIG = {
  mode: "local",
  google: false,
  supabase_url: null,
  supabase_anon_key: null,
};

export function loadAuthConfig(timeoutMs = 5000) {
  if (!configPromise) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    configPromise = api("/auth/config", { signal: controller.signal })
      .catch(() => {
        configPromise = null;
        return FALLBACK_CONFIG;
      })
      .finally(() => clearTimeout(timer));
  }
  return configPromise;
}

async function getClient() {
  const config = await loadAuthConfig();
  if (!config.google || !config.supabase_url || !config.supabase_anon_key) return null;
  if (!clientPromise) {
    clientPromise = import("@supabase/supabase-js").then(({ createClient }) =>
      createClient(config.supabase_url, config.supabase_anon_key, {
        auth: {
          persistSession: true,
          autoRefreshToken: true,
          detectSessionInUrl: true,
          flowType: "pkce",
        },
      }),
    );
  }
  return clientPromise;
}

export async function startGoogleSignIn() {
  const client = await getClient();
  if (!client) throw new Error("Google sign-in is not connected yet.");
  const redirectTo = `${window.location.origin}/auth/callback`;
  const { error } = await client.auth.signInWithOAuth({
    provider: "google",
    options: { redirectTo, queryParams: { prompt: "select_account" } },
  });
  if (error) throw new Error(error.message);
}

export async function finishGoogleSignIn() {
  const client = await getClient();
  if (!client) throw new Error("Google sign-in is not connected yet.");
  const params = new URLSearchParams(window.location.search);
  const code = params.get("code");
  if (code) {
    const { error } = await client.auth.exchangeCodeForSession(code);
    if (error) throw new Error(error.message);
  }
  const { data, error } = await client.auth.getSession();
  if (error) throw new Error(error.message);
  const token = data.session?.access_token;
  if (!token) throw new Error("Google sign-in did not finish. Try again.");
  setToken(token);
  return token;
}

export async function refreshCloudSession() {
  const client = await getClient();
  if (!client) return null;
  const { data } = await client.auth.getSession();
  const token = data.session?.access_token;
  if (token) setToken(token);
  return token || null;
}

export async function signOutCloud() {
  const client = await getClient();
  if (client) await client.auth.signOut();
}
