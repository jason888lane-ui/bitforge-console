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
    crumb.textContent = activeTab?.querySelector("span")?.textContent || "Overview";
  }

  tabs.forEach(tab => tab.addEventListener("click", () => showView(tab.dataset.view)));
  showView("overview");

  async function refreshHealth() {
    const topStatus = document.querySelector(".top-status");
    const apiMetric = document.querySelector(".metric:nth-child(1)");
    const value = apiMetric?.querySelector(".metric-value");
    const foot = apiMetric?.querySelector(".metric-foot");
    try {
      const response = await fetch("/health", {
        method: "GET",
        cache: "no-store",
        credentials: "same-origin",
        headers: { "Accept": "application/json" }
      });
      if (!response.ok) throw new Error("Health endpoint returned HTTP " + response.status);
      const health = await response.json();
      if (value) value.textContent = "Reachable";
      if (foot) foot.textContent = "Health endpoint responded; operational APIs not queried";
      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = "dot";
        topStatus.append(dot, document.createTextNode(" HEALTH ENDPOINT REACHABLE"));
      }
      const noticeTitle = document.querySelector(".notice b");
      const noticeText = document.querySelector(".notice p");
      if (noticeTitle) noticeTitle.textContent = "Backend health endpoint reachable — production mining is not verified.";
      if (noticeText) noticeText.textContent =
        "The health endpoint responded. This public dashboard intentionally does not request protected worker, share, ledger, or payout data. A secure authenticated operator session and verified mining services are still required.";
      const apiVersion = health.version || health.system || "BITFORGE";
      if (foot) foot.textContent = "Health response received · " + String(apiVersion);
    } catch {
      if (value) value.textContent = "Unavailable";
      if (foot) foot.textContent = "Health endpoint not reachable on this origin";
      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = "dot amber";
        topStatus.append(dot, document.createTextNode(" BACKEND NOT CONNECTED"));
      }
    }
  }

  refreshHealth();
  window.setInterval(refreshHealth, 30000);
})();
