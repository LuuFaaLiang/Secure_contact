fetch(document.currentScript.dataset.url).then(r => r.json()).then(s => {
  const css = getComputedStyle(document.documentElement);
  const c = n => css.getPropertyValue(n).trim();
  const palette = [c("--accent"), c("--amber"), "#7C5CFF", "#E5484D", "#30A46C", "#8B8D98"];
  Chart.defaults.color = c("--muted"); Chart.defaults.font.family = "Figtree, sans-serif";
  const mk = (id, type, labels, data) => new Chart(document.getElementById(id), {
    type, data: { labels, datasets: [{ data, backgroundColor: type === "line" ? c("--accent") + "33" : palette,
      borderColor: c("--accent"), borderRadius: 6, fill: true, tension: .35 }] },
    options: { plugins: { legend: { display: type === "doughnut", position: "bottom" } },
      scales: type === "doughnut" ? {} : { y: { beginAtZero: true, ticks: { precision: 0 } } } } });
  mk("c-daily", "bar", s.daily.labels, s.daily.values);
  mk("c-cat", "doughnut", Object.keys(s.categories), Object.values(s.categories));
  mk("c-month", "line", s.monthly.labels, s.monthly.values);
  mk("c-status", "doughnut", Object.keys(s.status), Object.values(s.status));
});
