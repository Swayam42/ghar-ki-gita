const TEXT_KEY = "gkg_text";
const THEME_KEY = "gkg_theme";

export function getTextScale() {
  return localStorage.getItem(TEXT_KEY) || "1";
}

export function getTheme() {
  return localStorage.getItem(THEME_KEY) || "light";
}

export function applyPrefs() {
  const scale = getTextScale();
  const theme = getTheme();
  document.documentElement.style.setProperty("--text-scale", scale);
  document.documentElement.dataset.theme = theme;
  const dark =
    theme === "dark" ||
    (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) {
    const landing = document.documentElement.classList.contains("landing-mode");
    meta.setAttribute("content", landing ? "#070707" : dark ? "#0F0F0F" : "#F6F5F2");
  }
}

export function setTextScale(value) {
  localStorage.setItem(TEXT_KEY, String(value));
  applyPrefs();
}

export function setTheme(value) {
  localStorage.setItem(THEME_KEY, value);
  applyPrefs();
}
