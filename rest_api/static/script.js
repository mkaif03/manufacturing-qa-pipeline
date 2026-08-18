document.addEventListener('DOMContentLoaded', () => {
    const els = {
        processed: document.getElementById('val-processed'),
        passed: document.getElementById('val-passed'),
        defects: document.getElementById('val-defects'),
        rateBadge: document.getElementById('rate-badge'),
        rateProgress: document.getElementById('rate-progress'),
        statusDot: document.getElementById('status-dot'),
        statusText: document.getElementById('status-text'),
        time: document.getElementById('last-updated-time'),
        timeframe: document.getElementById('timeframe-select')
    };

    let prevData = { processed: -1, passed: -1, defects: -1 };
    let trendChart = null;
    let importanceChart = null;
    let userRole = null;

    async function checkAuth() {
        try {
            const res = await fetch('/api/me');
            if (res.status === 401) {
                window.location.href = '/login';
                return false;
            }
            const data = await res.json();
            userRole = data.role;

            if (userRole === 'worker') {
                document.querySelector('.metrics-grid').style.display = 'none';
                document.querySelector('.controls').style.display = 'none';
            }
            return true;
        } catch (e) {
            console.error('Auth error', e);
            return false;
        }
    }

    function initCharts() {
        const tCtx = document.getElementById('trendChart').getContext('2d');
        trendChart = new Chart(tCtx, {
            type: 'line',
            data: { labels: [], datasets: [{ label: 'Defects', data: [], borderColor: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', fill: true, tension: 0.4 }] },
            options: { responsive: true, maintainAspectRatio: false, scales: { x: { display: false }, y: { beginAtZero: true } }, plugins: { legend: { display: false } } }
        });

        const iCtx = document.getElementById('importanceChart').getContext('2d');
        importanceChart = new Chart(iCtx, {
            type: 'bar',
            data: { labels: [], datasets: [{ label: 'Importance (%)', data: [], backgroundColor: '#3b82f6', borderRadius: 4 }] },
            options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, scales: { x: { beginAtZero: true, max: 100 } }, plugins: { legend: { display: false } } }
        });
    }

    function animateValueUpdate(element, newValue, oldValue) {
        if (newValue !== oldValue && oldValue !== -1) {
            element.classList.remove('pop');
            void element.offsetWidth;
            element.classList.add('pop');
            setTimeout(() => element.classList.remove('pop'), 300);
        }
        
        if (oldValue === -1 || isNaN(oldValue)) {
            element.textContent = newValue.toLocaleString();
            return;
        }

        const duration = 500;
        const start = performance.now();
        requestAnimationFrame(function animate(time) {
            let timeFraction = (time - start) / duration;
            if (timeFraction > 1) timeFraction = 1;
            const progress = 1 - Math.pow(1 - timeFraction, 3);
            const current = Math.floor(oldValue + (newValue - oldValue) * progress);
            element.textContent = current.toLocaleString();
            if (timeFraction < 1) requestAnimationFrame(animate);
            else element.textContent = newValue.toLocaleString();
        });
    }

    async function fetchMetrics() {
        if (userRole === 'worker') return;
        try {
            const tf = els.timeframe.value;
            const res = await fetch(`/api/metrics?timeframe=${tf}`);
            if (!res.ok) throw new Error('Network ok');
            const data = await res.json();
            
            const date = new Date(data.timestamp * 1000);
            els.time.textContent = date.toLocaleTimeString();

            animateValueUpdate(els.processed, data.total_processed, prevData.processed);
            animateValueUpdate(els.passed, data.total_passed, prevData.passed);
            animateValueUpdate(els.defects, data.total_defects, prevData.defects);

            prevData.processed = data.total_processed;
            prevData.passed = data.total_passed;
            prevData.defects = data.total_defects;

            const rate = data.defect_rate_percentage;
            els.rateBadge.textContent = `${rate.toFixed(2)}%`;
            els.rateProgress.style.width = `${Math.min((rate / 15) * 100, 100)}%`;

            els.statusText.textContent = data.current_status;
            els.statusDot.className = 'dot';
            els.rateBadge.className = 'rate-badge';
            els.defects.className = 'value';
            
            if (data.current_status === "Waiting for data") {
                els.statusDot.classList.add('warning');
                els.rateProgress.style.backgroundColor = 'var(--text-secondary)';
            } else if (rate > 7.0) {
                els.statusDot.classList.add('danger');
                els.rateBadge.classList.add('danger');
                els.defects.classList.add('highlight-danger', 'warning-state');
                els.rateProgress.style.backgroundColor = 'var(--status-danger)';
            } else if (rate > 3.0) {
                els.statusDot.classList.add('warning');
                els.rateBadge.classList.add('warning');
                els.rateProgress.style.backgroundColor = 'var(--status-warning)';
            } else {
                els.statusDot.classList.add('operational');
                els.rateProgress.style.backgroundColor = 'var(--accent-blue)';
            }
        } catch (error) {
            console.error(error);
            els.statusText.textContent = "Connection Lost";
            els.statusDot.className = 'dot danger';
        }
    }

    async function fetchCharts() {
        if (userRole === 'worker') return;
        try {
            const tf = els.timeframe.value;
            
            // Trend
            const tRes = await fetch(`/api/telemetry_trend?timeframe=${tf}`);
            if (tRes.ok) {
                const tData = await tRes.json();
                trendChart.data.labels = tData.map(d => new Date(d.time).toLocaleTimeString());
                trendChart.data.datasets[0].data = tData.map(d => d.defects);
                trendChart.update();
            }

            // Importance
            const iRes = await fetch('/api/feature_importance');
            if (iRes.ok) {
                const iData = await iRes.json();
                // Sort by importance
                const sorted = Object.entries(iData).sort((a, b) => b[1] - a[1]);
                importanceChart.data.labels = sorted.map(d => d[0].replace('_', ' ').toUpperCase());
                importanceChart.data.datasets[0].data = sorted.map(d => d[1] * 100);
                importanceChart.update();
            }
        } catch(e) { console.error(e); }
    }

    async function fetchMachineStatus() {
        try {
            const res = await fetch('/api/machines/status');
            if (res.ok) {
                const machines = await res.json();
                const container = document.getElementById('machine-cards');
                container.innerHTML = ''; // clear old cards
                
                machines.forEach(m => {
                    const isDefect = m.status === 'DEFECT';
                    const cardClass = isDefect ? 'defect' : 'optimal';
                    
                    // Highlight anomalies based on our known thresholds
                    const tempClass = m.temperature > 90 ? 'anomalous' : '';
                    const vibClass = m.vibration > 3.0 ? 'anomalous' : '';
                    const currClass = m.motor_current > 15.0 ? 'anomalous' : '';
                    const flowClass = m.coolant_flow < 4.0 ? 'anomalous' : '';

                    const cardHtml = `
                        <div class="machine-card ${cardClass}">
                            <div class="machine-card-header">
                                <h3>Machine: ${m.machine_id.split('-')[0].toUpperCase()}</h3>
                                <span class="machine-status-badge ${cardClass}">${m.status}</span>
                            </div>
                            <div class="telemetry-grid">
                                <div class="telemetry-item">
                                    <span class="telemetry-label">Temperature</span>
                                    <span class="telemetry-value ${tempClass}">${m.temperature.toFixed(2)} °C</span>
                                </div>
                                <div class="telemetry-item">
                                    <span class="telemetry-label">Vibration</span>
                                    <span class="telemetry-value ${vibClass}">${m.vibration.toFixed(2)} mm/s</span>
                                </div>
                                <div class="telemetry-item">
                                    <span class="telemetry-label">Motor Current</span>
                                    <span class="telemetry-value ${currClass}">${m.motor_current.toFixed(2)} A</span>
                                </div>
                                <div class="telemetry-item">
                                    <span class="telemetry-label">Coolant Flow</span>
                                    <span class="telemetry-value ${flowClass}">${m.coolant_flow.toFixed(2)} L/m</span>
                                </div>
                            </div>
                        </div>
                    `;
                    container.innerHTML += cardHtml;
                });
            }
        } catch (e) { console.error(e); }
    }

    els.timeframe.addEventListener('change', () => {
        // Reset counters so they animate up
        prevData = { processed: -1, passed: -1, defects: -1 };
        fetchMetrics();
        fetchCharts();
    });

    document.getElementById('btn-logout').addEventListener('click', async () => {
        await fetch('/api/logout', { method: 'POST' });
        window.location.href = '/login';
    });

    (async function init() {
        const isAuthed = await checkAuth();
        if (!isAuthed) return;

        if (userRole !== 'worker') {
            initCharts();
            fetchMetrics();
            fetchCharts();
            setInterval(fetchMetrics, 2000);
            setInterval(fetchCharts, 10000);
        }
        
        fetchMachineStatus();
        setInterval(fetchMachineStatus, 3000);
    })();
});
