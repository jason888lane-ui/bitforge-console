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
    if (crumb) {
      crumb.textContent = activeTab
        ? activeTab.querySelector("span")?.textContent ?? "Overview"
        : "Overview";
    }
  }

  tabs.forEach(tab => {
    tab.addEventListener("click", () => showView(tab.dataset.view));
  });
  showView("overview");

  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = String(value);
  };

  const setMetric = (index, value, foot) => {
    const metric = document.querySelectorAll(".metric")[index];
    if (!metric) return;
    const valueNode = metric.querySelector(".metric-value");
    const footNode = metric.querySelector(".metric-foot");
    if (valueNode) valueNode.textContent = value;
    if (footNode) footNode.textContent = foot;
  };

  const setEmptyCard = (selector, headingText, paragraphText) => {
    const card = document.querySelector(selector);
    if (!card) return;
    const heading = card.querySelector("h2, b");
    const paragraph = card.querySelector("p");
    if (heading) heading.textContent = headingText;
    if (paragraph) paragraph.textContent = paragraphText;
  };

  async function refreshDashboard() {
    const topStatus = document.querySelector(".top-status");
    try {
      const responses = await Promise.all([
        fetch("/api/pool/health", { cache: "no-store" }),
        fetch("/api/pool/node/status", { cache: "no-store" }),
        fetch("/api/pool/node/template", { cache: "no-store" })
      ]);

      if (responses.some(response => !response.ok)) {
        throw new Error("Pool API is not available");
      }

      const [health, node, template] = await Promise.all(
        responses.map(response => response.json())
      );

      if (health.status !== "ONLINE") {
        throw new Error("Operator API is not ready");
      }

      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = "dot";
        topStatus.append(dot, document.createTextNode(" BITCOIN NODE CONNECTED"));
      }

      setMetric(0, "Online", "BITFORGE operator API responding");
      setMetric(1, "Not verified", "Stratum listener and miner sessions not probed");
      setMetric(
        2,
        node.chain ?? "Unknown",
        `${node.blocks ?? "—"} blocks · ${node.network_matches ? "expected network" : "NETWORK MISMATCH"}`
      );
      setMetric(3, "Not reported", "Database and payout process health not exposed here");

      const noticeTitle = document.querySelector(".notice b");
      const noticeText = document.querySelector(".notice p");
      if (noticeTitle) {
        noticeTitle.textContent = node.network_matches
          ? "Bitcoin Core connected — miner activity is not yet verified."
          : "Bitcoin network mismatch — do not connect miners.";
      }
      if (noticeText) {
        noticeText.textContent =
          `Node template height ${template.height ?? "unknown"} with ${template.transactions ?? 0} transactions. This confirms node/template access only; it does not prove Stratum connectivity, accepted shares, accounting, or payouts.`;
      }

      setEmptyCard(
        "#workers .large-empty",
        "Miner connections not reported",
        "Worker and session counts will appear after the mining engine metrics are integrated."
      );
      setEmptyCard(
        "#shares .large-empty",
        "Share totals not reported",
        "Accepted and rejected share counts are not inferred from node status."
      );

      const activity = document.querySelector(".activity .empty");
      if (activity) {
        const heading = activity.querySelector("b");
        const paragraph = activity.querySelector("p");
        if (heading) heading.textContent = "No verified share feed";
        if (paragraph) paragraph.textContent =
          "The Bitcoin node is reachable. A live share feed will be displayed only after engine metrics are connected.";
      }

      const activityTag = document.querySelector(".activity .panel-head .tag");
      if (activityTag) activityTag.textContent = "NODE DATA ONLY";
    } catch {
      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = "dot amber";
        topStatus.append(dot, document.createTextNode(" POOL API NOT CONNECTED"));
      }
      setMetric(0, "Unavailable", "Waiting for secure API connection");
      setMetric(1, "Not verified", "Stratum listener status unavailable");
      setMetric(2, "Unknown", "Bitcoin node status unavailable");
      setMetric(3, "Not reported", "Accounting status unavailable");
    }
  }

  refreshDashboard();
  window.setInterval(refreshDashboard, 20000);
})();
