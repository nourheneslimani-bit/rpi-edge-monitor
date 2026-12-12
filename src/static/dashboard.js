// Tableau de bord : interroge l'API REST et met à jour cartes, graphiques et alertes.
const REFRESH_MS = window.REFRESH_MS || 2000;
const HISTORY_LIMIT = 150;

const fmtTime = (iso) => new Date(iso).toLocaleTimeString("fr-FR");
const fmtDate = (iso) => new Date(iso).toLocaleString("fr-FR");

function makeChart(id, color) {
  if (typeof Chart === "undefined") return null; // Chart.js indisponible (hors ligne)
  return new Chart(document.getElementById(id), {
    type: "line",
    data: {
      labels: [],
      datasets: [{
        data: [], borderColor: color, borderWidth: 2, tension: 0.25,
        pointRadius: [], pointBackgroundColor: "#ef4444", pointBorderColor: "#ef4444",
      }],
    },
    options: {
      animation: false, responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#94a3b8", maxTicksLimit: 6 }, grid: { color: "#334155" } },
        y: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
      },
    },
  });
}

const charts = {
  temperature: makeChart("chart-temperature", "#f97316"),
  humidity: makeChart("chart-humidity", "#38bdf8"),
  pressure: makeChart("chart-pressure", "#a78bfa"),
};

function setStatus(ok) {
  const el = document.getElementById("status");
  el.textContent = ok ? "en ligne" : "hors ligne";
  el.className = "badge " + (ok ? "ok" : "err");
}

async function getJSON(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(url + " -> " + res.status);
  return res.json();
}

function updateCards(m) {
  for (const key of ["temperature", "humidity", "pressure"]) {
    document.getElementById("v-" + key).textContent = m[key].toFixed(key === "pressure" ? 1 : 2);
    const z = m["z_" + key];
    document.getElementById("z-" + key).textContent = z.toFixed(2);
    document.getElementById("card-" + key).classList.toggle("alert", m.anomaly && Math.abs(z) > 3);
  }
  document.getElementById("v-presence").textContent = m.presence ? "Détectée" : "Aucune";
  document.getElementById("v-alert").textContent = m.anomaly ? "ALERTE" : "Normal";
  document.getElementById("v-alert").style.color = m.anomaly ? "#ef4444" : "#22c55e";
  document.getElementById("v-reason").textContent = m.reason || " ";
  document.getElementById("card-alert").classList.toggle("alert", m.anomaly);
  document.getElementById("updated").textContent = "Dernière mesure : " + fmtTime(m.timestamp);
}

function updateCharts(history) {
  const labels = history.map((m) => fmtTime(m.timestamp));
  const radius = history.map((m) => (m.anomaly ? 4 : 0)); // anomalies en points rouges
  for (const [key, chart] of Object.entries(charts)) {
    if (!chart) continue;
    chart.data.labels = labels;
    chart.data.datasets[0].data = history.map((m) => m[key]);
    chart.data.datasets[0].pointRadius = radius;
    chart.update();
  }
}

function escapeHTML(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function updateAlerts(alerts) {
  const body = document.getElementById("alerts-body");
  if (!alerts.length) {
    body.innerHTML = '<tr><td colspan="5" class="muted">Aucune alerte pour le moment.</td></tr>';
    return;
  }
  body.innerHTML = alerts.map((a) => `
    <tr>
      <td>${fmtDate(a.timestamp)}</td>
      <td>${a.temperature.toFixed(2)}</td>
      <td>${a.humidity.toFixed(2)}</td>
      <td>${a.pressure.toFixed(1)}</td>
      <td>${escapeHTML(a.reason)}</td>
    </tr>`).join("");
}

async function refresh() {
  try {
    const [latest, history, alerts] = await Promise.all([
      getJSON("/api/latest"),
      getJSON("/api/history?limit=" + HISTORY_LIMIT),
      getJSON("/api/alerts?limit=20"),
    ]);
    updateCards(latest);
    updateCharts(history);
    updateAlerts(alerts);
    setStatus(true);
  } catch (err) {
    console.warn(err);
    setStatus(false);
  }
}

refresh();
setInterval(refresh, REFRESH_MS);
