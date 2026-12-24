export async function proxyPoolApi({ request, env }, upstreamPath) {
  if (request.method !== "GET") {
    return json({ error: "Method not allowed" }, 405);
  }

  if (!env.POOL_API_ORIGIN || !env.POOL_API_TOKEN) {
    return json({ error: "Pool API proxy is not configured" }, 503);
  }

  let upstreamUrl;
  try {
    upstreamUrl = new URL(upstreamPath, env.POOL_API_ORIGIN);
    if (upstreamUrl.protocol !== "https:") {
      return json({ error: "Pool API origin must use HTTPS" }, 503);
    }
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
