import { proxyPoolApi } from "../../../../_shared/pool-proxy.js";

export async function onRequest(context) {
  return proxyPoolApi(context, "/api/v1/node/template");
}
