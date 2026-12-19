// Cloudflare Pages Function: serve /data/*.json by fetching it from the GitHub
// Pages copy, which the hourly workflow refreshes. The Cloudflare site itself
// only redeploys when the code changes, yet always shows the latest data.
const ORIGIN = "https://evel1in.github.io/market-sentiment/data/";

export async function onRequestGet({ params }) {
  const path = [].concat(params.path || []).join("/");
  if (!/^[\w.-]+\.json$/.test(path)) return new Response("Not found", { status: 404 });
  const upstream = await fetch(ORIGIN + path, { cf: { cacheTtl: 300, cacheEverything: true } });
  if (!upstream.ok) return new Response("Upstream error", { status: 502 });
  return new Response(upstream.body, {
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "public, max-age=120",
      "Access-Control-Allow-Origin": "*",
    },
  });
}
