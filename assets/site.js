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
})();
