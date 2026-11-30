(() => {
  const tabs = [...document.querySelectorAll("[data-view]")];
  const pages = [...document.querySelectorAll(".page")];
  const crumb = document.getElementById("crumb");

  function showView(name) {
    const selected = document.getElementById(name);
    if (!selected) return;
    pages.forEach(page => page.classList.toggle("active", page === selected));
    tabs.forEach(tab => tab.classList.toggle("active", tab.dataset.view === name));
    const activeTab = tabs.find(tab => tab.dataset.view === name);
    crumb.textContent = activeTab
      ? activeTab.querySelector("span").textContent
      : "Overview";
  }

  tabs.forEach(tab => {
    tab.addEventListener("click", () => showView(tab.dataset.view));
  });
  showView("overview");

  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = String(value);
  };

  async function refreshDashboard() {
    const topStatus = document.querySelector(".top-status");
    try {
      const [healthResponse, statsResponse] = await Promise.all([
        fetch("/health", { cache: "no-store" }),
        fetch("/stats", { cache: "no-store" })
      ]);
      if (!healthResponse.ok || !statsResponse.ok) {
        throw new Error("Backend health check failed");
      }
      const health = await healthResponse.json();
      const stats = await statsResponse.json();

      if (health.status !== "healthy" || health.database !== "connected") {
        throw new Error("Backend is not ready");
      }

      if (topStatus) {
        topStatus.textContent = "BACKEND CONNECTED";
        topStatus.insertAdjacentHTML("afterbegin", '<span class="dot"></span>');
      }

      const metrics = [...document.querySelectorAll(".metric")];
      if (metrics[0]) {
        setText(".metric:nth-child(1) .metric-value", "Online");
        const foot = metrics[0].querySelector(".metric-foot");
        if (foot) foot.textContent = "API and database connected";
      }
      if (metrics[1]) {
        setText(".metric:nth-child(2) .metric-value", "Private");
        const foot = metrics[1].querySelector(".metric-foot");
        if (foot) foot.textContent = "Stratum port is not publicly exposed";
      }
      if (metrics[3]) {
        setText(".metric:nth-child(4) .metric-value", "SQLite");
        const foot = metrics[3].querySelector(".metric-foot");
        if (foot) foot.textContent = `${stats.workers ?? 0} workers · ${stats.total_shares ?? 0} shares recorded`;
      }

      const noticeTitle = document.querySelector(".notice b");
      const noticeText = document.querySelector(".notice p");
      if (noticeTitle) noticeTitle.textContent = "Live backend connected — read-only dashboard.";
      if (noticeText) noticeText.textContent =
        "Health and aggregate pool statistics are live. Miner registration, share submission, and other write routes are not exposed publicly.";

      const workerCard = document.querySelector("#workers .large-empty");
      if (workerCard) {
        const heading = workerCard.querySelector("h2");
        const paragraph = workerCard.querySelector("p");
        if (heading) heading.textContent = `${stats.workers ?? 0} registered workers`;
        if (paragraph) paragraph.textContent =
          "Aggregate worker count is live. Individual worker records are not displayed on the public dashboard.";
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
        if (heading) heading.textContent =
          `${stats.accepted_shares ?? 0} accepted shares recorded`;
        if (paragraph) paragraph.textContent =
          `${stats.rejected_shares ?? 0} rejected and ${stats.pending_validation ?? 0} pending validation. The dashboard displays aggregate counts only.`;
      }

      const activityTag = document.querySelector(".activity .panel-head .tag");
      if (activityTag) activityTag.textContent = "LIVE AGGREGATE";
    } catch (error) {
      if (topStatus) topStatus.textContent = "BACKEND NOT CONNECTED";
      const firstMetric = document.querySelector(".metric");
      if (firstMetric) {
        const value = firstMetric.querySelector(".metric-value");
        const foot = firstMetric.querySelector(".metric-foot");
        if (value) value.textContent = "Unavailable";
        if (foot) foot.textContent = "Waiting for API connection";
      }
    }
  }

  refreshDashboard();
  window.setInterval(refreshDashboard, 20000);
})();
