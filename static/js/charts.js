// Admin Dashboard Analytics - Chart.js Engine

document.addEventListener('DOMContentLoaded', function () {
  const revChartElem    = document.getElementById('revenueChart');
  const diseaseChartElem = document.getElementById('diseaseChart');
  const deptChartElem   = document.getElementById('deptChart');

  if (!revChartElem && !diseaseChartElem && !deptChartElem) return;

  /* ── Detect dark mode ────────────────────────────────────── */
  const isDark = () => document.body.classList.contains('dark-mode');

  const gridColor   = () => isDark() ? 'rgba(255,255,255,0.07)' : 'rgba(0,0,0,0.06)';
  const tickColor   = () => isDark() ? '#94a3b8' : '#475569';
  const legendColor = () => isDark() ? '#cbd5e1' : '#334155';

  /* ── Global Chart.js defaults ────────────────────────────── */
  Chart.defaults.font.family = "'Inter','Outfit',system-ui,sans-serif";
  Chart.defaults.font.size   = 12;

  fetch('/admin/analytics-data')
    .then(res => res.json())
    .then(data => {

      /* ══════════════════════════════════════════════════════
         1. Revenue & Appointments Line Chart
      ══════════════════════════════════════════════════════ */
      if (revChartElem) {
        new Chart(revChartElem, {
          type: 'line',
          data: {
            labels: data.months,
            datasets: [
              {
                label: 'Revenue (₹)',
                data: data.revenue,
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59,130,246,0.12)',
                fill: true,
                tension: 0.42,
                pointBackgroundColor: '#3b82f6',
                pointRadius: 4,
                pointHoverRadius: 7,
                borderWidth: 2.5
              },
              {
                label: 'Appointments',
                data: data.appointments,
                borderColor: '#8b5cf6',
                backgroundColor: 'rgba(139,92,246,0.10)',
                fill: true,
                tension: 0.42,
                pointBackgroundColor: '#8b5cf6',
                pointRadius: 4,
                pointHoverRadius: 7,
                borderWidth: 2.5
              }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: true,
            interaction: { mode: 'index', intersect: false },
            plugins: {
              legend: {
                position: 'top',
                labels: { color: legendColor(), padding: 16, usePointStyle: true, pointStyleWidth: 10 }
              },
              tooltip: {
                backgroundColor: isDark() ? '#1e293b' : '#fff',
                borderColor: isDark() ? 'rgba(255,255,255,0.1)' : '#e2e8f0',
                borderWidth: 1,
                titleColor: isDark() ? '#f1f5f9' : '#0f172a',
                bodyColor:  isDark() ? '#94a3b8'  : '#475569',
                padding: 12,
                cornerRadius: 10
              }
            },
            scales: {
              x: {
                grid: { color: gridColor() },
                ticks: { color: tickColor() }
              },
              y: {
                beginAtZero: true,
                grid: { color: gridColor() },
                ticks: {
                  color: tickColor(),
                  stepSize: 1,
                  precision: 0,
                  callback: v => Number.isInteger(v) ? v : null
                }
              }
            }
          }
        });
      }

      /* ══════════════════════════════════════════════════════
         2. Disease Statistics Doughnut Chart
      ══════════════════════════════════════════════════════ */
      if (diseaseChartElem) {
        new Chart(diseaseChartElem, {
          type: 'doughnut',
          data: {
            labels: data.disease_labels,
            datasets: [{
              data: data.disease_data,
              backgroundColor: ['#ef4444','#f59e0b','#10b981','#3b82f6','#8b5cf6','#06b6d4'],
              borderWidth: 3,
              borderColor: isDark() ? '#0f172a' : '#ffffff',
              hoverBorderColor: '#fff',
              hoverOffset: 6
            }]
          },
          options: {
            responsive: true,
            cutout: '65%',
            plugins: {
              legend: {
                position: 'bottom',
                labels: { color: legendColor(), padding: 14, usePointStyle: true, pointStyleWidth: 10 }
              },
              tooltip: {
                backgroundColor: isDark() ? '#1e293b' : '#fff',
                borderColor: isDark() ? 'rgba(255,255,255,0.1)' : '#e2e8f0',
                borderWidth: 1,
                titleColor: isDark() ? '#f1f5f9' : '#0f172a',
                bodyColor:  isDark() ? '#94a3b8'  : '#475569',
                padding: 12,
                cornerRadius: 10
              }
            }
          }
        });
      }

      /* ══════════════════════════════════════════════════════
         3. Department Distribution Bar Chart  ← MAIN FIX
      ══════════════════════════════════════════════════════ */
      if (deptChartElem) {
        const deptCount = (data.dept_labels || []).length;

        /* Gradient bar colors — one per bar */
        const barColors = [
          '#0d9488','#2563eb','#7c3aed','#059669',
          '#db2777','#d97706','#0891b2','#16a34a'
        ];

        /* Build per-bar color array */
        const bgColors = (data.dept_data || []).map(
          (_, i) => barColors[i % barColors.length]
        );

        /* Max value → ensure y-axis max is a whole number ≥ actual max */
        const maxVal = Math.max(...(data.dept_data || [1]), 1);
        const yMax   = Math.ceil(maxVal);

        new Chart(deptChartElem, {
          type: 'bar',
          data: {
            labels: data.dept_labels,
            datasets: [{
              label: 'Registered Doctors',
              data: data.dept_data,
              backgroundColor: bgColors,
              borderRadius: 8,
              borderSkipped: false,
              barPercentage: 0.6,
              categoryPercentage: 0.72,
              hoverBackgroundColor: bgColors.map(c => c + 'cc')
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
              legend: {
                display: true,
                position: 'top',
                labels: {
                  color: legendColor(),
                  usePointStyle: true,
                  pointStyleWidth: 10,
                  padding: 16
                }
              },
              tooltip: {
                backgroundColor: isDark() ? '#1e293b' : '#fff',
                borderColor: isDark() ? 'rgba(255,255,255,0.1)' : '#e2e8f0',
                borderWidth: 1,
                titleColor: isDark() ? '#f1f5f9' : '#0f172a',
                bodyColor:  isDark() ? '#94a3b8'  : '#475569',
                padding: 12,
                cornerRadius: 10,
                callbacks: {
                  label: ctx => ` ${ctx.parsed.y} Doctor${ctx.parsed.y !== 1 ? 's' : ''}`
                }
              }
            },
            scales: {
              x: {
                grid: { display: false },
                border: { display: false },
                ticks: {
                  color: tickColor(),
                  maxRotation: 30,
                  font: { size: 11, weight: '500' }
                }
              },
              y: {
                beginAtZero: true,
                max: yMax + 1,           /* headroom above tallest bar     */
                grid: {
                  color: gridColor(),
                  drawBorder: false
                },
                border: { display: false },
                ticks: {
                  color: tickColor(),
                  stepSize: 1,           /* ← whole-number steps           */
                  precision: 0,          /* ← no decimal places            */
                  callback: function (value) {
                    /* Only show integers — skip any float tick labels */
                    return Number.isInteger(value) ? value : '';
                  },
                  font: { size: 11, weight: '600' }
                }
              }
            }
          }
        });
      }

    })
    .catch(err => console.error('Error loading analytics:', err));
});
