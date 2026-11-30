(() => {
  const tabs = [...document.querySelectorAll("[data-view]")];
  const pages = [...document.querySelectorAll(".page")];
  const crumb = document.getElementById("crumb");
  const apiMeta = document.querySelector('meta[name="bitforge-api-base"]');
  const configuredBase = (apiMeta?.content || "").trim();
  const localOverride = new URLSearchParams(window.location.search).get("api");
  let approvedLocalOverride = "";
  if (localOverride) {
    try {
      const candidate = new URL(localOverride);
      if (
        candidate.protocol === "http:" &&
        ["localhost", "127.0.0.1", "[::1]"].includes(candidate.hostname)
      ) {
        approvedLocalOverride = candidate.origin;
      }
    } catch (_error) {
      // Ignore malformed local development overrides.
    }
  }
  const API_BASE = (approvedLocalOverride || configuredBase || window.location.origin).replace(/\/+$/, "");

  function showView(name) {
    const selected = document.getElementById(name);
    if (!selected) return;
    pages.forEach(page => page.classList.toggle("active", page === selected));
    tabs.forEach(tab => tab.classList.toggle("active", tab.dataset.view === name));
    const activeTab = tabs.find(tab => tab.dataset.view === name);
    if (crumb) crumb.textContent = activeTab?.querySelector("span")?.textContent || "Overview";
  }

  tabs.forEach(tab => tab.addEventListener("click", () => showView(tab.dataset.view)));
  showView("overview");

  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = String(value);
  };

  function setTopStatus(connected) {
    const node = document.querySelector(".top-status");
    if (!node) return;
    node.replaceChildren();
    const dot = document.createElement("span");
    dot.className = connected ? "dot" : "dot amber";
    node.append(dot, document.createTextNode(connected ? "BACKEND CONNECTED" : "BACKEND NOT CONNECTED"));
  }

  async function getJSON(path) {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 5000);
    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: "GET",
        cache: "no-store",
        credentials: "omit",
        headers: { Accept: "application/json" },
        signal: controller.signal
      });
      if (!response.ok) throw new Error(`API returned HTTP ${response.status}`);
      return await response.json();
    } finally {
      window.clearTimeout(timeout);
    }
  }

  async function refreshDashboard() {
    try {
      const [health, stats] = await Promise.all([
        getJSON("/health"),
        getJSON("/stats")
      ]);
      if (health.status !== "healthy" || health.database !== "connected") {
        throw new Error("API health check is not ready");
      }

      setTopStatus(true);
      setText(".metric:nth-child(1) .metric-value", "Online");
      setText(".metric:nth-child(1) .metric-foot", "API and database health check passed");
      setText(".metric:nth-child(2) .metric-value", "Not verified");
      setText(".metric:nth-child(2) .metric-foot", "Stratum TCP/TLS status requires a separate runtime check");
      setText(".metric:nth-child(3) .metric-value", "Node unverified");
      setText(".metric:nth-child(3) .metric-foot", "Bitcoin Core status is admin-protected");
      setText(".metric:nth-child(4) .metric-value", "SQLite");
      setText(".metric:nth-child(4) .metric-foot", `${stats.workers ?? 0} workers · ${stats.total_shares ?? 0} shares recorded`);

      const noticeTitle = document.querySelector(".notice b");
      const noticeText = document.querySelector(".notice p");
      if (noticeTitle) noticeTitle.textContent = "Backend connected. Live mining is not yet verified.";
      if (noticeText) noticeText.textContent =
        "API health and aggregate database counts are live. This does not prove that an ASIC is connected, that a block can be submitted, or that payouts are operational.";

      const workerCard = document.querySelector("#workers .large-empty");
      if (workerCard) {
        const heading = workerCard.querySelector("h2");
        const paragraph = workerCard.querySelector("p");
        if (heading) heading.textContent = `${stats.workers ?? 0} registered workers`;
        if (paragraph) paragraph.textContent =
          "Aggregate worker count is live. Individual worker records remain protected behind admin authentication.";
      }

      const shareCard = document.querySelector("#shares .large-empty");
      if (shareCard) {
        const heading = shareCard.querySelector("h2");
        const paragraph = shareCard.querySelector("p");
        if (heading) heading.textContent = `${stats.total_shares ?? 0} recorded shares`;
        if (paragraph) paragraph.textContent =
          `${stats.accepted_shares ?? 0} accepted · ${stats.rejected_shares ?? 0} rejected · ${stats.pending_validation ?? 0} pending validation.`;
      }

      const activity = document.querySelector(".activity .empty");
      if (activity) {
        const heading = activity.querySelector("b");
        const paragraph = activity.querySelector("p");
        if (heading) heading.textContent = `${stats.accepted_shares ?? 0} accepted shares recorded`;
        if (paragraph) paragraph.textContent =
          `${stats.rejected_shares ?? 0} rejected and ${stats.pending_validation ?? 0} pending validation. Aggregate database totals only, not a live Stratum event stream.`;
      }

      const activityTag = document.querySelector(".activity .panel-head .tag");
      if (activityTag) activityTag.textContent = "LIVE AGGREGATE";
    } catch (_error) {
      setTopStatus(false);
      setText(".metric:nth-child(1) .metric-value", "Unavailable");
      setText(".metric:nth-child(1) .metric-foot", "Set the API base URL and allow this console origin");
    }
  }

  refreshDashboard();
  window.setInterval(refreshDashboard, 20000);
})();
