const API_ROUTES = new Map([
  ["/api/pool/health", "/health"],
  ["/api/pool/node/status", "/api/v1/node/status"],
  ["/api/pool/node/template", "/api/v1/node/template"],
]);

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname.startsWith("/api/")) {
      if (request.method !== "GET") {
        return json({ error: "Method not allowed" }, 405);
      }

      const upstreamPath = API_ROUTES.get(url.pathname);
      if (!upstreamPath) {
        return json({ error: "Unknown API route" }, 404);
      }

      if (!env.POOL_API_ORIGIN || !env.POOL_API_TOKEN) {
        return json({ error: "Pool API proxy is not configured" }, 503);
      }

      let upstreamUrl;
      try {
        upstreamUrl = new URL(upstreamPath, env.POOL_API_ORIGIN);
      } catch {
        return json({ error: "Pool API origin is invalid" }, 503);
      }

      try {
        const upstream = await fetch(upstreamUrl, {
          method: "GET",
          headers: {
            accept: "application/json",
            authorization: `Bearer ${env.POOL_API_TOKEN}`,
          },
          redirect: "manual",
        });

        const headers = new Headers(upstream.headers);
        headers.set("cache-control", "no-store");
        headers.set("x-content-type-options", "nosniff");
        headers.delete("set-cookie");

        return new Response(upstream.body, {
          status: upstream.status,
          headers,
        });
      } catch {
        return json({ error: "Pool API upstream is unavailable" }, 502);
      }
    }

    return env.ASSETS.fetch(request);
  },
};
