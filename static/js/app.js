/**
 * CARBONLOG INTELLIGENCE - Enterprise Frontend Engine
 * Version: 1.0.0
 * Role: Senior Full Stack Engineer (Google)
 */

"use strict";

const CarbonLog = (() => {
    const STORAGE_KEY = 'carbonlog_user_id';
    
    // Design System Brand Colors matched from HSL
    const THEME = {
        primary: '#10b981', // Emerald Green
        blue: '#3b82f6',    // Royal Blue
        purple: '#8b5cf6',  // Innovation Purple
        textMuted: '#64748b',
        gridColor: 'rgba(255, 255, 255, 0.05)'
    };

    /**
     * Stored identity persistence
     */
    const getStoredUser = () => localStorage.getItem(STORAGE_KEY);
    const setStoredUser = (uid) => uid && localStorage.setItem(STORAGE_KEY, uid.trim());

    /**
     * UI element display utilities
     */
    const toggleElement = (id, show) => {
        const el = document.getElementById(id);
        if (el) el.classList.toggle('hidden', !show);
    };

    /**
     * Lucide Icons initialisation
     */
    const initLucide = () => {
        if (window.lucide) {
            window.lucide.createIcons();
        }
    };

    /**
     * Chart Breakdown Doughnut
     */
    const initBreakdownChart = (canvasId, data) => {
        const ctx = document.getElementById(canvasId);
        if (!ctx || !data || !window.Chart) return;

        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.map(item => item.category),
                datasets: [{
                    data: data.map(item => item.kg),
                    backgroundColor: [THEME.primary, THEME.blue, THEME.purple],
                    borderWidth: 0,
                    hoverOffset: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'bottom',
                        labels: {
                            color: '#94a3b8',
                            font: { family: 'Inter', size: 12 }
                        }
                    }
                },
                cutout: '70%'
            }
        });
    };

    /**
     * Line Chart for Emissions History
     */
    const initTrendChart = (canvasId, history) => {
        const ctx = document.getElementById(canvasId);
        if (!ctx || !history || !window.Chart) return;

        new Chart(ctx, {
            type: 'line',
            data: {
                labels: history.map(r => r.month_label),
                datasets: [{
                    label: 'Total Emissions (kg CO₂e)',
                    data: history.map(r => r.total),
                    borderColor: THEME.purple,
                    backgroundColor: 'rgba(139, 92, 246, 0.08)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.35
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        grid: { color: THEME.gridColor },
                        ticks: { color: THEME.textMuted }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: THEME.textMuted }
                    }
                }
            }
        });
    };

    /**
     * Form POST Handler
     */
    const handleCalculator = () => {
        const form = document.getElementById('calculate-form');
        if (!form) return;

        // Auto-populate user_id if present
        const storedId = getStoredUser();
        if (storedId) {
            const inputUser = form.querySelector('#user_id');
            if (inputUser) inputUser.value = storedId;
        }

        form.addEventListener('submit', async (e) => {
            e.preventDefault();

            // Structure exact JSON payload expected by POST /calculate
            const userIdVal = document.getElementById('user_id').value.trim();
            const monthLabelVal = document.getElementById('month_label').value.trim();
            const distanceKmVal = parseFloat(document.getElementById('distance_km').value);
            const transportModeVal = document.getElementById('transport_mode').value;
            const electricityKwhVal = parseFloat(document.getElementById('electricity_kwh').value);
            const efficiencyTierVal = document.getElementById('efficiency_tier').value;
            const dietDaysVal = parseInt(document.getElementById('diet_days').value, 10);
            const dietTypeVal = document.getElementById('diet_type').value;

            const payload = {
                user_id: userIdVal,
                month_label: monthLabelVal,
                distance_km: distanceKmVal,
                transport_mode: transportModeVal,
                electricity_kwh: electricityKwhVal,
                efficiency_tier: efficiencyTierVal,
                diet_days: dietDaysVal,
                diet_type: dietTypeVal
            };

            // Toggle visual loading indicator
            form.classList.add('hidden');
            toggleElement('results-loading', true);

            try {
                const response = await fetch('/calculate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) {
                    const errData = await response.json();
                    throw new Error(errData.description || 'Calculation failed');
                }

                // Cache credentials and proceed to Dashboard
                setStoredUser(userIdVal);
                window.location.href = `/dashboard?user_id=${encodeURIComponent(userIdVal)}`;

            } catch (error) {
                // Restore form
                toggleElement('results-loading', false);
                form.classList.remove('hidden');
                
                alert(`Environmental Engine Error: ${error.message}`);
            }
        });
    };

    /**
     * Dashboard Initialization
     */
    const handleDashboard = () => {
        const breakdownCanvas = document.getElementById('dashboard-breakdown-chart');
        if (breakdownCanvas) {
            try {
                const rawData = breakdownCanvas.getAttribute('data-breakdown');
                if (rawData) {
                    const data = JSON.parse(rawData);
                    initBreakdownChart('dashboard-breakdown-chart', data);
                }
            } catch (e) {
                console.error("Dashboard chart parsing failed:", e);
            }
        }

        const trendCanvas = document.getElementById('dashboard-trend-chart');
        if (trendCanvas) {
            const historyRows = document.querySelectorAll('.table tbody tr');
            const historyData = Array.from(historyRows).map(row => {
                const month = row.cells[0].innerText.trim();
                const totalText = row.cells[4].innerText.replace(' kg CO₂e', '');
                return {
                    month_label: month,
                    total: parseFloat(totalText)
                };
            }).reverse();

            if (historyData.length > 0) {
                initTrendChart('dashboard-trend-chart', historyData);
            }
        }

        // Auto-redirect URL query param sync
        const urlParams = new URLSearchParams(window.location.search);
        const userId = urlParams.get('user_id') || getStoredUser();
        if (!urlParams.has('user_id') && userId) {
            window.location.href = `/dashboard?user_id=${encodeURIComponent(userId)}`;
            return;
        }

        // Handle What-If Simulation on Dashboard
        const whatIfPanel = document.getElementById('what-if-panel');
        if (whatIfPanel && userId) {
            fetch('/what-if', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: userId })
            })
            .then(res => {
                if (res.ok) return res.json();
                throw new Error("No context in-session");
            })
            .then(data => {
                const container = document.getElementById('what-if-container');
                if (container && data.scenarios && data.scenarios.length > 0) {
                    whatIfPanel.classList.remove('hidden');
                    container.innerHTML = data.scenarios.map(s => `
                        <div class="col-span-4 card" style="background: var(--bg-primary);">
                            <div class="flex-between" style="margin-bottom: var(--space-2); flex-wrap: wrap; gap: var(--space-1);">
                                <span class="caption" style="color: var(--accent-purple); font-size: 0.7rem;">${s.category} Alternative</span>
                                <span class="badge badge-success">-${s.savings.toFixed(1)} kg</span>
                            </div>
                            <h4 style="font-size: 1.1rem; margin-bottom: var(--space-2);">${s.alternative}</h4>
                            <div class="flex-between" style="font-size: 0.85rem; margin-bottom: var(--space-1);">
                                <span class="body-sm">Simulated Total</span>
                                <strong style="color: var(--text-primary);">${s.new_total.toFixed(1)} kg</strong>
                            </div>
                            <div class="flex-between" style="font-size: 0.85rem;">
                                <span class="body-sm">Savings Ratio</span>
                                <strong style="color: var(--accent-primary); font-weight: 600;">-${s.percent.toFixed(1)}%</strong>
                            </div>
                        </div>
                    `).join('');
                }
            })
            .catch(err => {
                console.log("What-If simulation not active for this session:", err.message);
            });
        }
    };

    /**
     * History Search Context
     */
    const handleHistory = () => {
        const searchInput = document.getElementById('history-search');
        if (!searchInput) return;

        const form = searchInput.closest('form');
        if (form) {
            form.addEventListener('submit', () => {
                setStoredUser(searchInput.value.trim());
            });
        }

        if (!searchInput.value) {
            const storedId = getStoredUser();
            if (storedId) searchInput.value = storedId;
        }
    };

    /**
     * Smooth page elements reveal animations via GSAP
     */
    const initAnimations = () => {
        const reveals = document.querySelectorAll('.reveal');
        reveals.forEach(el => el.classList.add('active'));

        if (window.gsap) {
            gsap.from(".reveal", {
                duration: 0.7,
                y: 15,
                opacity: 0,
                stagger: 0.1,
                ease: "power2.out"
            });
        }
    };

    /**
     * Responsive Toggle Navigation Drawer
     */
    const handleNavigation = () => {
        const toggle = document.querySelector('.mobile-toggle');
        const menu = document.querySelector('.nav-menu');

        if (toggle && menu) {
            toggle.addEventListener('click', () => {
                const expanded = toggle.getAttribute('aria-expanded') === 'true';
                toggle.setAttribute('aria-expanded', !expanded);
                menu.classList.toggle('mobile-active');
            });
        }
    };

    /**
     * Engine Initialisation
     */
    const init = () => {
        initLucide();
        handleNavigation();

        const path = window.location.pathname;
        if (path === '/' || path.includes('calculator')) {
            handleCalculator();
        } else if (path.includes('dashboard')) {
            handleDashboard();
        } else if (path.includes('history')) {
            handleHistory();
        }

        initAnimations();
    };

    return { init };
})();

// Document Ready Bootstrap
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', CarbonLog.init);
} else {
    CarbonLog.init();
}
