import QRCode from "qrcode";

export function joinMessage(familyName, url) {
  return `Namaste. Tap this link to join ${familyName} on Ghar Ki Gita. Fill in your details and you are in. You do not need to type a code.\n${url}`;
}

export async function makeJoinQr(url) {
  return QRCode.toDataURL(url, {
    margin: 1,
    width: 280,
    color: { dark: "#111111", light: "#ffffff" },
  });
}

export async function shareJoinLink(familyName, url) {
  const text = joinMessage(familyName, url);
  if (navigator.share) {
    await navigator.share({ title: "Join our family", text, url });
    return "shared";
  }
  window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank", "noopener");
  return "whatsapp";
}
