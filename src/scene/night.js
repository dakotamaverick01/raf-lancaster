// Night fill that follows the seat (S4 cuts). Each material that glows a little "so the dark stays readable"
// registers its base self-glow here; when the director cuts to another seat, refill() rescales them all to that
// seat's ctx.night.fill (lanc-inside.js NIGHT). Costs nothing per frame: numbers change only at a cut.

export function nightFill(ctx, mat, emiBase, wearBase = null) {
  const f = ctx.night?.fill ?? 1;
  if (emiBase != null) mat.emissiveIntensity = emiBase * f;
  const wear = mat.userData.wear;
  if (wear && wearBase != null) wear.uWearFill.value = wearBase * f;
  (ctx.nightMats ||= []).push([mat, emiBase, wearBase]);
  return mat;
}

export function refill(ctx) {
  const f = ctx.night?.fill ?? 1;
  for (const [mat, emi, wear] of ctx.nightMats || []) {
    if (emi != null) mat.emissiveIntensity = emi * f;
    if (wear != null && mat.userData.wear) mat.userData.wear.uWearFill.value = wear * f;
  }
}
