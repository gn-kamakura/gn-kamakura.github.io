// Stripe webhook(checkout.session.completed) → GitHub Actions(repository_dispatch)。個人情報は渡さずセッションIDのみ。
// 必要なシークレット: BEACON_STRIPE_WEBHOOK_SECRET, BEACON_GITHUB_TOKEN(このリポジトリのcontents:write相当の細粒度トークン)
const enc = new TextEncoder();
async function verify(raw: string, header: string, secret: string) {
  const parts = Object.fromEntries(header.split(",").map((p) => p.split("=") as [string, string]));
  const t = parts["t"], v1 = parts["v1"];
  if (!t || !v1 || Math.abs(Date.now() / 1000 - Number(t)) > 300) return false;
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(`${t}.${raw}`));
  const hex = [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return hex === v1;
}
Deno.serve(async (req) => {
  const secret = Deno.env.get("BEACON_STRIPE_WEBHOOK_SECRET"), gh = Deno.env.get("BEACON_GITHUB_TOKEN");
  if (!secret || !gh) return new Response("not configured", { status: 503 }); // 未設定のまま署名検証しない
  const raw = await req.text();
  if (!(await verify(raw, req.headers.get("stripe-signature") ?? "", secret))) return new Response("bad signature", { status: 400 });
  const ev = JSON.parse(raw);
  if (ev.type !== "checkout.session.completed" && ev.type !== "checkout.session.async_payment_succeeded") return new Response("ignored");
  const r = await fetch("https://api.github.com/repos/gn-kamakura/gn-kamakura.github.io/dispatches", {
    method: "POST",
    headers: { Authorization: `Bearer ${gh}`, Accept: "application/vnd.github+json" },
    body: JSON.stringify({ event_type: "beacon_order", client_payload: { session_id: ev.data.object.id } }),
  });
  return new Response(r.ok ? "ok" : "dispatch failed", { status: r.ok ? 200 : 500 });
});
