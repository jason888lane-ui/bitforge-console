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

  const formatHashrate = value => {
    const units = ["H/s", "kH/s", "MH/s", "GH/s", "TH/s", "PH/s", "EH/s"];
    let rate = Number(value) || 0;
    let unit = 0;
    while (rate >= 1000 && unit < units.length - 1) {
      rate /= 1000;
      unit += 1;
    }
    return `${rate.toFixed(2)} ${units[unit]}`;
  };

  async function refreshDashboard() {
    const topStatus = document.querySelector(".top-status");
    try {
      const responses = await Promise.all([
        fetch("/api/pool/health", { cache: "no-store" }),
        fetch("/api/pool/summary", { cache: "no-store" }),
        fetch("/api/pool/shares", { cache: "no-store" }),
        fetch("/api/pool/node/status", { cache: "no-store" })
      ]);

      if (responses.some(response => !response.ok)) {
        throw new Error("Pool API is not available");
      }

      const [health, summary, shares, node] = await Promise.all(
        responses.map(response => response.json())
      );

      const engineHealthy = health.status === "healthy";
      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = engineHealthy ? "dot" : "dot amber";
        topStatus.append(
          dot,
          document.createTextNode(
            engineHealthy ? " POOL ENGINE HEALTHY" : " POOL ENGINE DEGRADED"
          )
        );
      }

      const databaseStatus = health.checks?.database ?? "unknown";
      const tdpStatus = health.checks?.tdp ?? "unknown";
      setMetric(
        0,
        engineHealthy ? "Healthy" : "Degraded",
        `Database ${databaseStatus} · TDP ${tdpStatus}`
      );
      setMetric(
        1,
        `${summary.total_miners ?? 0} miners`,
        `${formatHashrate(summary.total_hash_rate)} reported pool hashrate`
      );
      setMetric(
        2,
        node.chain ?? "Unknown",
        `${node.blocks ?? "—"} blocks · ${node.network_matches ? "expected network" : "NETWORK MISMATCH"}`
      );
      setMetric(
        3,
        databaseStatus,
        "PostgreSQL health reported by the pool engine"
      );

      const noticeTitle = document.querySelector(".notice b");
      const noticeText = document.querySelector(".notice p");
      if (noticeTitle) {
        noticeTitle.textContent =
          engineHealthy && node.network_matches
            ? "Pool engine and Bitcoin node are reporting healthy status."
            : "Pool health or Bitcoin network needs attention.";
      }
      if (noticeText) {
        noticeText.textContent =
          `Engine version ${health.version ?? "unknown"} · uptime ${health.uptime_readable ?? "unknown"} · Bitcoin Core ${node.version ?? "unknown"}. This dashboard reports engine/database/node status; it does not guarantee earnings or payout completion.`;
      }

      setEmptyCard(
        "#workers .large-empty",
        `${summary.total_miners ?? 0} miners recorded`,
        `Reported pool hashrate: ${formatHashrate(summary.total_hash_rate)}. Individual worker sessions are not displayed in this summary view.`
      );
      setEmptyCard(
        "#shares .large-empty",
        `${shares.accepted_1d ?? 0} accepted · ${shares.rejected_1d ?? 0} rejected (24h)`,
        `14-day totals: ${shares.accepted_14d ?? 0} accepted · ${shares.rejected_14d ?? 0} rejected. Values are supplied by the mining engine.`
      );

      const activity = document.querySelector(".activity .empty");
      if (activity) {
        const heading = activity.querySelector("b");
        const paragraph = activity.querySelector("p");
        if (heading) {
          heading.textContent = `${summary.blocks_found?.length ?? 0} found blocks recorded`;
        }
        if (paragraph) {
          paragraph.textContent =
            `${shares.accepted_1d ?? 0} accepted and ${shares.rejected_1d ?? 0} rejected shares in the last 24 hours. Detailed events are not yet shown in this feed.`;
        }
      }

      const activityTag = document.querySelector(".activity .panel-head .tag");
      if (activityTag) activityTag.textContent = "ENGINE METRICS";
    } catch {
      if (topStatus) {
        topStatus.replaceChildren();
        const dot = document.createElement("span");
        dot.className = "dot amber";
        topStatus.append(dot, document.createTextNode(" POOL API NOT CONNECTED"));
      }
      setMetric(0, "Unavailable", "Waiting for secure API connection");
      setMetric(1, "Not reported", "Pool metrics unavailable");
      setMetric(2, "Unknown", "Bitcoin node status unavailable");
      setMetric(3, "Not reported", "Database status unavailable");
    }
  }

  refreshDashboard();
  window.setInterval(refreshDashboard, 20000);
})();
