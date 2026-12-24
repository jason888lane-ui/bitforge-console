import assert from "node:assert/strict";
import test from "node:test";

import { proxyPoolApi } from "../../functions/_shared/pool-proxy.js";

test("rejects non-GET requests", async () => {
  const request = new Request("https://console.example/api/pool/node/status", {
    method: "POST",
  });
  const response = await proxyPoolApi({ request, env: {} }, "/api/v1/node/status");

  assert.equal(response.status, 405);
});

test("fails closed when proxy secrets are missing", async () => {
  const request = new Request("https://console.example/api/pool/node/status");
  const response = await proxyPoolApi({ request, env: {} }, "/api/v1/node/status");

  assert.equal(response.status, 503);
  assert.match((await response.json()).error, /not configured/);
});

test("requires HTTPS for the upstream API origin", async () => {
  const request = new Request("https://console.example/api/pool/node/status");
  const env = {
    POOL_API_ORIGIN: "http://private.example",
    POOL_API_TOKEN: "test-token",
  };
  const response = await proxyPoolApi({ request, env }, "/api/v1/node/status");

  assert.equal(response.status, 503);
  assert.match((await response.json()).error, /HTTPS/);
});

test("forwards only the configured path with bearer authentication", async () => {
  const originalFetch = globalThis.fetch;
  let capturedUrl;
  let capturedInit;

  globalThis.fetch = async (url, init) => {
    capturedUrl = String(url);
    capturedInit = init;
    return new Response(JSON.stringify({ chain: "regtest" }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  };

  try {
    const request = new Request("https://console.example/api/pool/node/status");
    const env = {
      POOL_API_ORIGIN: "https://pool-api.example/",
      POOL_API_TOKEN: "test-token",
    };
    const response = await proxyPoolApi(
      { request, env },
      "/api/v1/node/status",
    );

    assert.equal(response.status, 200);
    assert.equal(capturedUrl, "https://pool-api.example/api/v1/node/status");
    assert.equal(capturedInit.headers.authorization, "Bearer test-token");
    assert.equal(capturedInit.redirect, "manual");
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.deepEqual(await response.json(), { chain: "regtest" });
  } finally {
    globalThis.fetch = originalFetch;
  }
});


test("health route maps to the authenticated engine-health adapter endpoint", async () => {
  const originalFetch = globalThis.fetch;
  let capturedUrl;

  globalThis.fetch = async url => {
    capturedUrl = String(url);
    return new Response(JSON.stringify({ status: "healthy" }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  };

  try {
    const { onRequest } = await import("../../functions/api/pool/health.js");
    const request = new Request("https://console.example/api/pool/health");
    const env = {
      POOL_API_ORIGIN: "https://operator-api.example",
      POOL_API_TOKEN: "test-token",
    };
    const response = await onRequest({ request, env });

    assert.equal(response.status, 200);
    assert.equal(capturedUrl, "https://operator-api.example/api/v1/pool/health");
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("summary route maps to the allowlisted engine summary endpoint", async () => {
  const originalFetch = globalThis.fetch;
  let capturedUrl;

  globalThis.fetch = async url => {
    capturedUrl = String(url);
    return new Response(JSON.stringify({ total_miners: 0 }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  };

  try {
    const { onRequest } = await import("../../functions/api/pool/summary.js");
    const request = new Request("https://console.example/api/pool/summary");
    const env = {
      POOL_API_ORIGIN: "https://operator-api.example",
      POOL_API_TOKEN: "test-token",
    };
    const response = await onRequest({ request, env });

    assert.equal(response.status, 200);
    assert.equal(capturedUrl, "https://operator-api.example/api/v1/pool/summary");
  } finally {
    globalThis.fetch = originalFetch;
  }
});
