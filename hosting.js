(() => {
  document.querySelectorAll("[data-copy]").forEach(button => {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy.replace(/&#10;/g, "\n"));
        const old = button.textContent; button.textContent = "Copied";
        setTimeout(() => button.textContent = old, 1500);
      } catch { button.textContent = "Clipboard unavailable"; }
    });
  });
  const el = id => document.getElementById(id);
  const check = el("check-node");
  check.addEventListener("click", async () => {
    check.disabled = true; check.textContent = "Checking…";
    el("node-state").textContent = "Checking local API";
    el("node-message").textContent = "Requesting http://127.0.0.1:8080/node/status";
    el("orb").className = "orb";
    try {
      const response = await fetch("http://127.0.0.1:8080/node/status", {cache:"no-store"});
      if (!response.ok) throw new Error("API returned HTTP " + response.status);
      const data = await response.json();
      el("node-state").textContent = data.connected ? "Bitcoin Core connected" : "Node not connected";
      el("node-message").textContent = data.initial_block_download ? "Initial block download is still in progress." : "Node RPC responded successfully.";
      el("orb").className = "orb " + (data.connected ? "ok" : "bad");
      el("network").textContent = data.network || "—";
      el("height").textContent = Number(data.blocks || 0).toLocaleString();
      el("headers").textContent = Number(data.headers || 0).toLocaleString();
      el("sync").textContent = data.initial_block_download ? "Syncing" : "Current";
    } catch (error) {
      el("node-state").textContent = "Could not reach local node API";
      el("node-message").textContent = error instanceof TypeError ? "The browser blocked the local request or the API is offline. Open the local status URL directly to test it." : error.message;
      el("orb").className = "orb bad";
      ["network","height","headers","sync"].forEach(id => el(id).textContent = "—");
    } finally { check.disabled = false; check.textContent = "Check local node"; }
  });
})();