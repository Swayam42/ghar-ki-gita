export function rememberFamily(familyId) {
  if (familyId) sessionStorage.setItem("gkg_family_id", familyId);
}

export function pickFamily(list) {
  const rows = list || [];
  const wanted = sessionStorage.getItem("gkg_family_id");
  return (
    rows.find((item) => (item.id || item.family_id) === wanted && item.status === "active")
    || rows.find((item) => item.status === "active")
    || rows[0]
    || null
  );
}
