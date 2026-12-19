const ORIGIN = "https://evel1in.github.io/market-sentiment/data/";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/data/")) return env.ASSETS.fetch(request);

    const path = url.pathname.slice("/data/".length);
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
  },
};
