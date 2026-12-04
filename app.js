/* ==============================================================================
   POWERBI EXECUTIVE SUITE - APPLICATION LOGIC & CHART RENDERER
   ============================================================================== */

let dashboardData = null;
let charts = {};
let currentVehicle = "All";

document.addEventListener("DOMContentLoaded", async () => {
    try {
        const response = await fetch("dashboard_data.json");
        dashboardData = await response.json();
        
        initTabs();
        initSlicers();
        renderPage1();
        renderPage2("All");
        renderPage3();
    } catch (err) {
        console.error("Error loading dashboard data:", err);
    }
});

// ==============================================================================
// TAB NAVIGATION LOGIC
// ==============================================================================
function initTabs() {
    const tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            
            const targetPage = btn.getAttribute("data-page");
            document.querySelectorAll(".page-section").forEach(p => p.classList.remove("active"));
            document.getElementById(targetPage).classList.add("active");

            // Charts drawn while their page is hidden come out blank, so redraw when the page opens
            if (targetPage === "page2") renderPage2(currentVehicle);
            if (targetPage === "page3") renderPage3();
        });
    });
}

function initSlicers() {
    const slicerBtns = document.querySelectorAll("#vehicleSlicers .btn-slicer");
    slicerBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            slicerBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            const vType = btn.getAttribute("data-vehicle");
            currentVehicle = vType;
            renderPage2(vType);
        });
    });
}

// ==============================================================================
// PAGE 1 RENDERER
// ==============================================================================
function renderPage1() {
    if (!dashboardData) return;
    const kpis = dashboardData.kpis;
    
    // Update KPI Text
    document.getElementById("kpiFulfillment").innerText = `${kpis.fulfillment_rate}%`;
    document.getElementById("kpiAbandonment").innerText = `${kpis.abandonment_rate}%`;
    document.getElementById("kpiLeakage").innerText = `₹${(kpis.gross_revenue_leakage / 1000000).toFixed(2)}M`;
    document.getElementById("kpiProductivity").innerText = `₹${kpis.hourly_productivity.toFixed(2)}`;
    document.getElementById("kpiActiveDrivers").innerText = kpis.active_drivers.toLocaleString();
    
    // Render Sparklines
    const hourlyFulfillment = dashboardData.hourly_trend.map(h => h.fulfillment_rate);
    renderSparkline("sparkFulfillment", hourlyFulfillment, "#EF4444");
    renderSparkline("sparkAbandonment", hourlyFulfillment.map(r => +(100 - r).toFixed(2)), "#F59E0B");

    // Hourly Trend Chart (Searches vs Fulfillment Rate %)
    const ctxHourly = document.getElementById("hourlyTrendChart").getContext("2d");
    if (charts.hourly) charts.hourly.destroy();

    const hours = dashboardData.hourly_trend.map(d => d.hour);
    const searches = dashboardData.hourly_trend.map(d => d.searches);
    const rates = dashboardData.hourly_trend.map(d => d.fulfillment_rate);

    charts.hourly = new Chart(ctxHourly, {
        type: 'bar',
        data: {
            labels: hours,
            datasets: [
                {
                    label: 'Fulfillment Rate %',
                    data: rates,
                    type: 'line',
                    borderColor: '#EF4444',
                    borderWidth: 3,
                    yAxisID: 'yRate',
                    tension: 0.3,
                    pointRadius: 4,
                    pointBackgroundColor: '#EF4444'
                },
                {
                    label: 'Ride Searches',
                    data: searches,
                    backgroundColor: 'rgba(6, 182, 212, 0.3)',
                    borderColor: '#06B6D4',
                    borderWidth: 1,
                    yAxisID: 'ySearches',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94A3B8' } }
            },
            scales: {
                x: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                ySearches: {
                    type: 'linear',
                    position: 'left',
                    ticks: { color: '#94A3B8' },
                    grid: { color: 'rgba(255,255,255,0.05)' }
                },
                yRate: {
                    type: 'linear',
                    position: 'right',
                    max: 100,
                    ticks: { color: '#EF4444', callback: v => v + '%' },
                    grid: { drawOnChartArea: false }
                }
            }
        }
    });

    // Spatial Grid Chips
    const spatialGrid = document.getElementById("spatialHexGrid");
    spatialGrid.innerHTML = "";
    dashboardData.hexagons.slice(0, 15).forEach(hex => {
        let statusClass = "starved";
        if (hex.match_rate >= 75) statusClass = "healthy";
        else if (hex.match_rate >= 55) statusClass = "balanced";

        const chip = document.createElement("div");
        chip.className = `hex-chip ${statusClass}`;
        chip.innerHTML = `
            <div class="hex-chip-title">${hex.locality_name}</div>
            <div class="hex-chip-val"><span>Match Rate:</span> <strong>${hex.match_rate}%</strong></div>
            <div class="hex-chip-val"><span>Demand/Supply:</span> <strong>${hex.demand_supply_ratio}x</strong></div>
            <div class="hex-chip-val"><span>Surge:</span> <strong>${hex.avg_surge}x</strong></div>
        `;
        spatialGrid.appendChild(chip);
    });

    // Starved Hex Table
    const tableBody = document.querySelector("#starvedHexTable tbody");
    tableBody.innerHTML = "";
    dashboardData.hexagons.slice(0, 10).forEach((hex, idx) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><code>${hex.h3_hex_id}</code></td>
            <td><strong>${hex.locality_name}</strong></td>
            <td><span class="badge info">${hex.zone_type}</span></td>
            <td>${hex.total_demand.toLocaleString()}</td>
            <td>${hex.completed_rides.toLocaleString()}</td>
            <td><strong class="text-rose">${hex.demand_supply_ratio}x</strong></td>
            <td><strong class="${hex.match_rate < 55 ? 'text-rose' : 'text-amber'}">${hex.match_rate}%</strong></td>
            <td>${hex.avg_surge}x</td>
            <td><strong>₹${hex.revenue_leakage.toLocaleString()}</strong></td>
        `;
        tableBody.appendChild(tr);
    });
}

function renderSparkline(canvasId, dataPoints, color) {
    const ctx = document.getElementById(canvasId).getContext("2d");
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: dataPoints.map((_, i) => i),
            datasets: [{
                data: dataPoints,
                borderColor: color,
                borderWidth: 2,
                pointRadius: 0,
                fill: false,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false }, tooltip: { enabled: false } },
            scales: { x: { display: false }, y: { display: false } }
        }
    });
}

// ==============================================================================
// PAGE 2 RENDERER
// ==============================================================================
function renderHeatmap(vehicleType = "All") {
    const container = document.getElementById("unfulfilledHeatmap");
    const rows = dashboardData.unfulfilled_heatmap[vehicleType] || dashboardData.unfulfilled_heatmap["All"];
    const maxValue = Math.max(1, ...rows.flatMap(r => r.values));

    const hourHeaders = Array.from({ length: 24 }, (_, h) => `<div class="heat-hour">${String(h).padStart(2, "0")}</div>`).join("");
    const cells = rows.map(row => {
        const label = `<div class="heat-label" title="${row.locality_name}">${row.locality_name}</div>`;
        const tiles = row.values.map((v, h) => {
            const alpha = v === 0 ? 0.03 : 0.1 + (v / maxValue) * 0.85;
            return `<div class="heat-cell" style="background: rgba(239, 68, 68, ${alpha.toFixed(2)})" title="${row.locality_name}, ${String(h).padStart(2, "0")}:00: ${v} unfulfilled"></div>`;
        }).join("");
        return label + tiles;
    }).join("");

    container.innerHTML = `<div class="heat-grid"><div></div>${hourHeaders}${cells}</div>`;
}

function renderPage2(vehicleType = "All") {
    if (!dashboardData) return;
    renderHeatmap(vehicleType);

    // Funnel Visual
    const funnelData = dashboardData.funnel[vehicleType] || dashboardData.funnel["All"];
    const funnelContainer = document.getElementById("funnelVisual");
    funnelContainer.innerHTML = "";
    
    funnelData.forEach(step => {
        const stepDiv = document.createElement("div");
        stepDiv.className = "funnel-step";
        stepDiv.innerHTML = `
            <div class="funnel-bar" style="width: ${step.pct}%"></div>
            <div class="funnel-content">
                <span>${step.stage}</span>
                <span><strong>${step.count.toLocaleString()}</strong> (${step.pct}%)</span>
            </div>
        `;
        funnelContainer.appendChild(stepDiv);
    });

    // Cancellation Reason Chart
    const ctxCancel = document.getElementById("cancelReasonChart").getContext("2d");
    if (charts.cancel) charts.cancel.destroy();
    
    charts.cancel = new Chart(ctxCancel, {
        type: 'doughnut',
        data: {
            labels: dashboardData.cancel_reasons.map(c => c.reason),
            datasets: [{
                data: dashboardData.cancel_reasons.map(c => c.count),
                backgroundColor: ['#EF4444', '#F59E0B', '#06B6D4', '#94A3B8'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#94A3B8', font: { size: 12 } } }
            }
        }
    });

    // Dynamic Surge Elasticity Chart
    const ctxSurge = document.getElementById("surgeElasticityChart").getContext("2d");
    if (charts.surge) charts.surge.destroy();
    
    charts.surge = new Chart(ctxSurge, {
        type: 'line',
        data: {
            labels: dashboardData.surge_elasticity.map(s => s.surge_range),
            datasets: [{
                label: 'Rider Abandonment Rate %',
                data: dashboardData.surge_elasticity.map(s => s.abandonment_rate),
                borderColor: '#F59E0B',
                backgroundColor: 'rgba(245, 158, 11, 0.15)',
                fill: true,
                borderWidth: 3,
                tension: 0.3,
                pointRadius: 5,
                pointBackgroundColor: '#F59E0B'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#94A3B8' } } },
            scales: {
                x: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#94A3B8', callback: v => v + '%' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });
}

// ==============================================================================
// PAGE 3 RENDERER
// ==============================================================================
function renderPage3() {
    if (!dashboardData) return;

    // Earnings Distribution Histogram
    const ctxEarnings = document.getElementById("earningsDistChart").getContext("2d");
    if (charts.earnings) charts.earnings.destroy();

    const buckets = dashboardData.earnings_distribution.map(d => d.bucket);
    const activeData = dashboardData.earnings_distribution.map(d => d.active_drivers);
    const churnData = dashboardData.earnings_distribution.map(d => d.churned_drivers);

    charts.earnings = new Chart(ctxEarnings, {
        type: 'bar',
        data: {
            labels: buckets,
            datasets: [
                {
                    label: 'Active Drivers',
                    data: activeData,
                    backgroundColor: 'rgba(16, 185, 129, 0.7)',
                    borderRadius: 4
                },
                {
                    label: 'Churned Drivers',
                    data: churnData,
                    backgroundColor: 'rgba(239, 68, 68, 0.8)',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#94A3B8' } } },
            scales: {
                x: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });

    // High Risk Churn Roster Table
    const rosterBody = document.querySelector("#churnRosterTable tbody");
    rosterBody.innerHTML = "";

    dashboardData.high_risk_roster.forEach(d => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><code>${d.driver_id}</code></td>
            <td><strong>${d.name}</strong></td>
            <td><span class="badge info">${d.platform_tier}</span></td>
            <td>${d.vehicle_type}</td>
            <td>${d.avg_daily_hours} hrs</td>
            <td><strong class="text-rose">${d.rides_completed_30d}</strong></td>
            <td><span class="badge danger">${d.risk_bucket}</span></td>
            <td>${d.recommended_action}</td>
            <td><button class="btn-trigger" onclick="triggerAction('${d.driver_id}', '${d.name}', '${d.recommended_action}')">Flag for Review</button></td>
        `;
        rosterBody.appendChild(tr);
    });
}

function triggerAction(driverId, name, recommendedAction) {
    alert(`Demo only: nothing was sent.\nDriver ${name} (${driverId}) is flagged for review: ${recommendedAction}.`);
}
