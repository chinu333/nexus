/**
 * ═══════════════════════════════════════════════════════════
 *  NEXUS — Dashboard Module
 *  KPIs, shipment list, detail panel, AI chat, event ticker
 * ═══════════════════════════════════════════════════════════
 */

const Dashboard = {
    refreshInterval: null,
    activeFilter: 'all',
    searchQuery: '',

    async init() {
        NexusMap.init('map');
        await this.loadAll();
        this.bindEvents();
        this.startAutoRefresh();
    },

    async loadAll() {
        await Promise.all([
            this.loadKPIs(),
            this.loadShipments(),
            this.loadFleet(),
        ]);
        NEXUS.updateNotifBadge();
        this.loadEventTicker();
    },

    // ── KPIs ──────────────────────────────────────────────
    async loadKPIs() {
        const k = await NEXUS.getKPIs();
        if (!k) return;
        NEXUS.state.kpis = k;

        const set = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.textContent = val;
        };
        set('kpi-active', k.in_transit);
        set('kpi-ontime', k.on_time_rate + '%');
        set('kpi-delayed', k.delayed);
        set('kpi-exceptions', k.exceptions);
        set('kpi-delivered', k.delivered);
        set('kpi-drivers', k.active_drivers);

        set('kpi-active-sub', `of ${k.total_shipments} total`);
        set('kpi-delayed-sub', `${k.critical_alerts} critical alerts`);
        set('kpi-delivered-sub', `${k.scheduled} scheduled`);
        set('kpi-drivers-sub', `of ${k.total_drivers} total`);
    },

    // ── Shipments List ────────────────────────────────────
    async loadShipments() {
        const params = {};
        if (this.activeFilter !== 'all') {
            params.status = this.activeFilter;
        }
        if (this.searchQuery) {
            params.search = this.searchQuery;
        }
        const shipments = await NEXUS.getShipments(params);
        if (!shipments) return;
        NEXUS.state.shipments = shipments;
        this.renderShipmentList(shipments);
    },

    renderShipmentList(shipments) {
        const list = document.getElementById('shipment-list');
        if (!list) return;

        const count = document.getElementById('shipment-count');
        if (count) count.textContent = shipments.length;

        list.innerHTML = shipments.map(s => `
            <div class="shipment-item ${NEXUS.state.selectedShipment?.tracking_id === s.tracking_id ? 'active' : ''}"
                 data-id="${s.tracking_id}" onclick="Dashboard.selectShipment('${s.tracking_id}')">
                <div class="shipment-status-dot status-${s.status}"></div>
                <div class="shipment-info">
                    <div class="shipment-id">${s.tracking_id}</div>
                    <div class="shipment-route">${s.origin_city}, ${s.origin_state} → ${s.dest_city}, ${s.dest_state}</div>
                </div>
                <div class="shipment-meta">
                    <div class="shipment-progress">${s.progress_pct?.toFixed(0) || 0}%</div>
                    <div class="shipment-eta-small">${NEXUS.utils.statusLabel(s.status)}</div>
                </div>
            </div>
        `).join('');
    },

    // ── Select Shipment ───────────────────────────────────
    async selectShipment(trackingId) {
        const data = await NEXUS.getShipment(trackingId);
        if (!data || data.error) return;

        NEXUS.state.selectedShipment = data;

        // Update list highlighting
        document.querySelectorAll('.shipment-item').forEach(el => {
            el.classList.toggle('active', el.dataset.id === trackingId);
        });

        // Fill detail panel
        this.fillDetailPanel(data);
        NEXUS.openDetailPanel();

        // Show route on map — fitBounds shows full origin→destination
        const routeData = await NEXUS.getShipmentRoute(trackingId);
        NexusMap.showRoute(routeData, data);

        // Load weather for this shipment
        this.loadWeather(trackingId);
    },

    fillDetailPanel(s) {
        const set = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.innerHTML = val;
        };

        set('detail-tracking-id', s.tracking_id);
        set('detail-status', `<span class="detail-status-badge badge-${s.status}">
            <span class="shipment-status-dot status-${s.status}"></span>
            ${NEXUS.utils.statusLabel(s.status)}</span>`);

        // Route visual
        const progress = s.progress_pct || 0;
        set('detail-route', `
            <div class="route-visual">
                <div class="route-point">
                    <div class="route-dot origin"></div>
                    <div class="route-city">${s.origin_city}, ${s.origin_state}</div>
                </div>
                <div class="route-line">
                    <div class="route-line-fill" style="width:${progress}%"></div>
                    <div class="route-truck" style="left:${progress}%">🚛</div>
                </div>
                <div class="route-point">
                    <div class="route-dot dest"></div>
                    <div class="route-city">${s.dest_city}, ${s.dest_state}</div>
                </div>
            </div>
            <div class="progress-bar"><div class="progress-fill" style="width:${progress}%"></div></div>
            <div style="display:flex;justify-content:space-between;margin-top:6px">
                <span style="font-size:11px;color:#8a94a6">${progress.toFixed(1)}% complete</span>
                <span style="font-size:11px;color:#8a94a6">${s.distance_remaining?.toFixed(0) || 0} mi remaining</span>
            </div>
        `);

        // Shipment info grid
        set('detail-info', `
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">Priority</div>
                    <div class="info-value" style="color:${s.priority === 'critical' ? '#ff5252' : s.priority === 'high' ? '#ffab00' : '#00b4d8'}">${(s.priority || '').toUpperCase()}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Distance</div>
                    <div class="info-value mono">${s.distance_miles?.toLocaleString() || 0} mi</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Cargo</div>
                    <div class="info-value">${s.cargo_type || '—'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Weight</div>
                    <div class="info-value mono">${s.cargo_weight_lbs?.toLocaleString() || 0} lbs</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Pickup</div>
                    <div class="info-value">${NEXUS.utils.formatDate(s.actual_pickup || s.scheduled_pickup)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Est. Delivery</div>
                    <div class="info-value">${NEXUS.utils.formatDate(s.estimated_delivery)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Shipper</div>
                    <div class="info-value">${s.shipper_name || '—'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Receiver</div>
                    <div class="info-value">${s.receiver_name || '—'}</div>
                </div>
                ${s.temperature_required ? `
                <div class="info-item">
                    <div class="info-label">Temp Required</div>
                    <div class="info-value mono">${s.temperature_required}°F</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Temp Current</div>
                    <div class="info-value mono" style="color:${Math.abs(s.temperature_current - s.temperature_required) > 5 ? '#ff5252' : '#00e676'}">${s.temperature_current}°F</div>
                </div>` : ''}
            </div>
        `);

        // Driver & vehicle
        if (s.driver) {
            set('detail-driver', `
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Driver</div>
                        <div class="info-value">${s.driver.name}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Phone</div>
                        <div class="info-value mono">${s.driver.phone}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Rating</div>
                        <div class="info-value">⭐ ${s.driver.rating}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Status</div>
                        <div class="info-value">${NEXUS.utils.statusLabel(s.driver.status)}</div>
                    </div>
                </div>
            `);
        }

        if (s.vehicle) {
            set('detail-vehicle', `
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Vehicle</div>
                        <div class="info-value">${s.vehicle.make} ${s.vehicle.model}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Plate</div>
                        <div class="info-value mono">${s.vehicle.plate_number}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Type</div>
                        <div class="info-value">${NEXUS.utils.statusLabel(s.vehicle.type)}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">ELD</div>
                        <div class="info-value mono">${s.vehicle.eld_device_id}</div>
                    </div>
                </div>
            `);
        }

        // Checkpoints
        if (s.checkpoints && s.checkpoints.length) {
            set('detail-checkpoints', s.checkpoints.map(cp => {
                const cls = cp.status === 'departed' ? 'completed' : cp.status === 'arrived' ? 'current' : '';
                return `
                    <div class="checkpoint-item ${cls}">
                        <div class="checkpoint-dot"></div>
                        <div class="checkpoint-name">${cp.name} — ${cp.city}, ${cp.state}</div>
                        <div class="checkpoint-detail">${cp.status === 'pending' ? 'ETA: ' + NEXUS.utils.formatDate(cp.planned_arrival) : 
                            cp.status === 'arrived' ? 'Arrived: ' + NEXUS.utils.formatDate(cp.actual_arrival) : 
                            'Cleared: ' + NEXUS.utils.formatDate(cp.actual_departure)}</div>
                    </div>`;
            }).join(''));
        }

        // Events
        if (s.events && s.events.length) {
            const iconMap = {
                location_update: { icon: '📍', cls: 'location' },
                status_change: { icon: '🔄', cls: 'status' },
                checkpoint: { icon: '✓', cls: 'status' },
                delay: { icon: '⏱', cls: 'delay' },
                weather: { icon: '☁', cls: 'weather' },
                exception: { icon: '⚠', cls: 'exception' },
                system: { icon: '⚙', cls: 'system' },
            };
            set('detail-events', s.events.slice(0, 15).map(ev => {
                const ic = iconMap[ev.event_type] || iconMap.system;
                return `
                    <div class="event-item">
                        <div class="event-icon ${ic.cls}">${ic.icon}</div>
                        <div class="event-info">
                            <div class="event-title">${NEXUS.utils.esc(ev.title)}</div>
                            <div class="event-desc">${NEXUS.utils.esc(ev.description)}</div>
                            <div class="event-time">${NEXUS.utils.formatDate(ev.timestamp)}</div>
                        </div>
                    </div>`;
            }).join(''));
        }

        // Clear previous AI response
        const aiResp = document.getElementById('ai-response');
        if (aiResp) { aiResp.classList.remove('visible'); aiResp.innerHTML = ''; }
    },

    // ── Weather Panel ─────────────────────────────────────
    async loadWeather(trackingId) {
        const weatherDiv = document.getElementById('detail-weather');
        if (!weatherDiv) return;
        weatherDiv.innerHTML = '<div class="skeleton" style="height:80px;width:100%"></div>';

        try {
            const [current, routeWeather] = await Promise.all([
                NEXUS.getWeather(trackingId),
                NEXUS.getWeatherAlongRoute(trackingId, 5),
            ]);

            if (!current || current.error) {
                weatherDiv.innerHTML = '<div style="color:#8a94a6;font-size:12px">Weather data unavailable</div>';
                return;
            }

            const iconMap = {
                'clear': '☀️', 'sunny': '☀️', 'mostly sunny': '🌤️',
                'partly cloudy': '⛅', 'partly sunny': '⛅',
                'mostly cloudy': '🌥️', 'cloudy': '☁️', 'overcast': '☁️',
                'rain': '🌧️', 'light rain': '🌦️', 'showers': '🌧️', 'drizzle': '🌦️',
                'thunderstorm': '⛈️', 'snow': '❄️', 'light snow': '🌨️',
                'fog': '🌫️', 'haze': '🌫️', 'windy': '💨',
            };
            const getIcon = (desc) => {
                if (!desc) return '🌡️';
                const d = desc.toLowerCase();
                for (const [k, v] of Object.entries(iconMap)) {
                    if (d.includes(k)) return v;
                }
                return '🌡️';
            };

            let html = `
                <div class="weather-current">
                    <div class="weather-main">
                        <span class="weather-icon-lg">${getIcon(current.description)}</span>
                        <div>
                            <div class="weather-temp">${current.temperature_f != null ? Math.round(current.temperature_f) + '°F' : '--'}</div>
                            <div class="weather-desc">${NEXUS.utils.esc(current.description || 'N/A')}</div>
                        </div>
                    </div>
                    <div class="weather-details-grid">
                        <div>💨 ${current.wind_speed_mph != null ? current.wind_speed_mph + ' mph ' + (current.wind_direction || '') : '--'}</div>
                        <div>💧 ${current.humidity != null ? current.humidity + '%' : '--'}</div>
                        <div>👁️ ${current.visibility_miles != null ? current.visibility_miles + ' mi' : '--'}</div>
                        <div>☁️ ${current.cloud_cover != null ? current.cloud_cover + '%' : '--'}</div>
                    </div>
                    ${current.source === 'azure_maps_weather' ? '<div class="weather-source">Live — Azure Maps Weather</div>' : '<div class="weather-source">Simulated weather data</div>'}
                </div>
            `;

            // Route weather strip
            if (routeWeather && routeWeather.length > 1) {
                html += '<div class="weather-route-strip">';
                html += '<div class="weather-route-label">Weather Along Route</div>';
                html += '<div class="weather-route-points">';
                routeWeather.forEach((wp, i) => {
                    const label = i === 0 ? 'Start' : i === routeWeather.length - 1 ? 'Dest' : `${wp.route_position}%`;
                    html += `
                        <div class="weather-route-point" title="${NEXUS.utils.esc(wp.description || '')} ${wp.temperature_f != null ? Math.round(wp.temperature_f) + '°F' : ''}">
                            <div class="wrp-icon">${getIcon(wp.description)}</div>
                            <div class="wrp-temp">${wp.temperature_f != null ? Math.round(wp.temperature_f) + '°' : '--'}</div>
                            <div class="wrp-label">${label}</div>
                        </div>`;
                });
                html += '</div></div>';
            }

            weatherDiv.innerHTML = html;
        } catch (err) {
            console.error('[NEXUS] Weather load error:', err);
            weatherDiv.innerHTML = '<div style="color:#8a94a6;font-size:12px">Failed to load weather</div>';
        }
    },

    // ── Fleet / Map ───────────────────────────────────────
    async loadFleet() {
        const fleet = await NEXUS.getFleet();
        if (!fleet) return;
        NEXUS.state.fleet = fleet;
        this.filterFleetMarkers();
    },

    filterFleetMarkers() {
        const fleet = NEXUS.state.fleet;
        if (!fleet) return;
        const f = this.activeFilter;
        const filtered = (!f || f === 'all')
            ? fleet
            : fleet.filter(t => t.status === f);
        NexusMap.updateFleet(filtered);
    },

    // ── Event Ticker ──────────────────────────────────────
    async loadEventTicker() {
        const data = await NEXUS.api('/dashboard/recent-events');
        if (!data) return;
        const container = document.getElementById('ticker-items');
        if (!container) return;

        const typeColors = {
            location_update: '#00b4d8', status_change: '#00e676',
            delay: '#ffab00', weather: '#7b2ff7', exception: '#ff5252', system: '#5a6478',
        };

        container.innerHTML = data.slice(0, 12).map(ev => `
            <div class="ticker-card">
                <div class="ticker-type" style="color:${typeColors[ev.event_type] || '#8a94a6'}">${ev.event_type.replace(/_/g, ' ')}</div>
                <div class="ticker-text">${NEXUS.utils.esc(ev.description || ev.title)}</div>
                <div class="ticker-time">${NEXUS.utils.formatDate(ev.timestamp)}</div>
            </div>
        `).join('');
    },

    // ── AI Chat ───────────────────────────────────────────
    async askAI() {
        const input = document.getElementById('ai-input');
        const responseDiv = document.getElementById('ai-response');
        if (!input || !responseDiv) return;

        const query = input.value.trim();
        if (!query) return;

        responseDiv.innerHTML = '<div class="skeleton" style="height:40px;width:100%"></div>';
        responseDiv.classList.add('visible');
        input.value = '';

        const shipmentId = NEXUS.state.selectedShipment?.tracking_id;
        const result = await NEXUS.askAgent(query, { shipment_id: shipmentId });

        if (result) {
            const agentName = (result.agent || result.orchestrator_routed_to || 'nexus').replace(/_/g, ' ');
            const response = result.response || JSON.stringify(result);
            responseDiv.innerHTML = `
                <div class="agent-tag">${agentName} agent</div>
                <div>${NEXUS.utils.esc(response)}</div>
            `;
        } else {
            responseDiv.innerHTML = '<div style="color:#ff5252">Failed to get response. Try again.</div>';
        }
        responseDiv.classList.add('visible');

        responseDiv.scrollTop = 0;
    },

    // ── Events ────────────────────────────────────────────
    bindEvents() {
        const ticker = document.querySelector('.event-ticker');
        if (ticker) {
            const footerObserver = new ResizeObserver(() => {
                document.documentElement.style.setProperty(
                    '--detail-footer-height', `${ticker.getBoundingClientRect().height}px`
                );
            });
            footerObserver.observe(ticker);
        }

        // Shipment search
        const searchInput = document.getElementById('shipment-search');
        if (searchInput) {
            let debounce;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(debounce);
                debounce = setTimeout(() => {
                    this.searchQuery = e.target.value.trim();
                    this.loadShipments();
                }, 300);
            });
        }

        // Map filter buttons
        document.querySelectorAll('.map-filter-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.map-filter-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.activeFilter = btn.dataset.filter;
                this.loadShipments();
                this.filterFleetMarkers();
            });
        });

        // Detail close
        document.querySelector('.detail-close')?.addEventListener('click', () => {
            NEXUS.closeDetailPanel();
            NexusMap.resetView();
        });

        // AI input enter key
        document.getElementById('ai-input')?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
                e.preventDefault();
                this.askAI();
            }
        });

        // Global search
        document.getElementById('global-search')?.addEventListener('input', (e) => {
            this.searchQuery = e.target.value.trim();
            let debounce;
            clearTimeout(debounce);
            debounce = setTimeout(() => this.loadShipments(), 300);
        });

        // Real-time notification badge refresh
        document.addEventListener('nexus:notification', () => {
            NEXUS.updateNotifBadge();
        });
    },

    startAutoRefresh() {
        this.refreshInterval = setInterval(() => {
            this.loadKPIs();
            this.loadFleet();
            NEXUS.updateNotifBadge();
        }, 30000);
    },

    // ── Route Planner Panel ──────────────────────────────
    async showRoutePlanner() {
        const panel = document.getElementById('route-planner-panel');
        if (!panel) return;
        panel.classList.add('open');
        await this.filterRoutePlanner('in_transit');
    },

    closeRoutePlanner() {
        document.getElementById('route-planner-panel')?.classList.remove('open');
        NexusMap.clearRoute();
    },

    async filterRoutePlanner(status, btn) {
        // Update active filter button
        if (btn) {
            document.querySelectorAll('.rp-filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        }

        const list = document.getElementById('route-planner-list');
        if (!list) return;
        list.innerHTML = '<div class="skeleton" style="height:60px;margin:8px 0"></div>';

        const params = {};
        if (status && status !== 'all') params.status = status;
        const shipments = await NEXUS.getShipments(params);
        if (!shipments || shipments.length === 0) {
            list.innerHTML = '<div style="color:#8a94a6;padding:20px;text-align:center">No shipments found</div>';
            return;
        }

        list.innerHTML = shipments.map(s => {
            const dist = s.total_distance_miles ? Math.round(s.total_distance_miles) : '—';
            const remaining = s.distance_remaining ? Math.round(s.distance_remaining) : '—';
            const pct = (s.progress_pct || 0).toFixed(0);
            const statusColor = {
                in_transit: '#00b4d8', delayed: '#ffab00', delivered: '#00e676',
                exception: '#ff5252', scheduled: '#5a6478', picked_up: '#00f5d4',
            }[s.status] || '#8a94a6';
            return `
                <div class="rp-item" data-id="${s.tracking_id}" onclick="Dashboard.viewRoute('${s.tracking_id}', this)">
                    <div style="width:4px;height:36px;border-radius:2px;background:${statusColor};flex-shrink:0"></div>
                    <div class="rp-item-route">
                        <div class="rp-item-id">${s.tracking_id}</div>
                        <div class="rp-item-cities">${s.origin_city}, ${s.origin_state} → ${s.dest_city}, ${s.dest_state}</div>
                        <div class="rp-item-meta">${NEXUS.utils.statusLabel(s.status)} · ${s.cargo_type || 'General'} · ${s.priority || 'medium'} priority</div>
                    </div>
                    <div class="rp-item-stats">
                        <div class="rp-item-dist">${remaining} mi</div>
                        <div class="rp-item-pct">${pct}% of ${dist} mi</div>
                    </div>
                </div>`;
        }).join('');
    },

    async viewRoute(trackingId, el) {
        // Highlight selected item
        document.querySelectorAll('.rp-item').forEach(i => i.classList.remove('active'));
        if (el) el.classList.add('active');

        // Store selected route for AI analysis
        this._rpSelectedId = trackingId;

        // Fetch shipment and route data, show on map
        const [data, routeData] = await Promise.all([
            NEXUS.getShipment(trackingId),
            NEXUS.getShipmentRoute(trackingId),
        ]);
        if (routeData && data) {
            NexusMap.showRoute(routeData, data);
        }

        // Show the AI analysis section and reset previous result
        const aiSection = document.getElementById('rp-ai-section');
        const aiResult = document.getElementById('rp-ai-result');
        const aiBtn = document.getElementById('rp-ai-btn');
        if (aiSection) {
            aiSection.style.display = 'block';
            aiResult.innerHTML = '';
            aiBtn.disabled = false;
            aiBtn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Analyze with Azure OpenAI';
        }
    },

    async analyzeRouteAI() {
        const trackingId = this._rpSelectedId;
        if (!trackingId) return;

        const btn = document.getElementById('rp-ai-btn');
        const result = document.getElementById('rp-ai-result');
        if (!btn || !result) return;

        // Show loading state
        btn.disabled = true;
        btn.innerHTML = '<span class="rp-ai-sparkle spin">✦</span> Analyzing…';
        result.innerHTML = '<div class="rp-ai-loading"><div class="rp-ai-pulse"></div><span>Azure OpenAI is analyzing route, weather & conditions…</span></div>';

        try {
            const data = await NEXUS.api(`/shipments/${trackingId}/route-analysis`);
            if (!data || data.error) {
                result.innerHTML = `<div style="color:#ff5252;font-size:12px;padding:8px 0">${data?.error || 'Analysis failed'}</div>`;
                btn.disabled = false;
                btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Retry Analysis';
                return;
            }

            const a = data.analysis || {};
            const meta = data.route_meta || {};
            const riskColors = { low: '#00e676', medium: '#ffab00', high: '#ff5252' };
            const riskColor = riskColors[a.risk_level] || '#8a94a6';

            let html = `
                <div class="rp-ai-card">
                    <div class="rp-ai-header">
                        <div class="rp-ai-route-label">${meta.origin} → ${meta.destination}</div>
                        <div class="rp-ai-risk" style="background:${riskColor}20;color:${riskColor};border:1px solid ${riskColor}40">
                            ${(a.risk_level || 'N/A').toUpperCase()} RISK
                        </div>
                    </div>
                    <div class="rp-ai-summary">${a.summary || ''}</div>

                    <div class="rp-ai-metrics">
                        <div class="rp-ai-metric">
                            <div class="rp-ai-metric-val">${a.eta_confidence || 'N/A'}</div>
                            <div class="rp-ai-metric-lbl">ETA Confidence</div>
                        </div>
                        <div class="rp-ai-metric">
                            <div class="rp-ai-metric-val">${a.fuel_estimate_gallons ? Math.round(a.fuel_estimate_gallons) + ' gal' : 'N/A'}</div>
                            <div class="rp-ai-metric-lbl">Fuel Est.</div>
                        </div>
                        <div class="rp-ai-metric">
                            <div class="rp-ai-metric-val">${a.co2_estimate_lbs ? Math.round(a.co2_estimate_lbs) + ' lbs' : 'N/A'}</div>
                            <div class="rp-ai-metric-lbl">CO₂ Est.</div>
                        </div>
                    </div>

                    <div class="rp-ai-section-label">🌤️ Weather Impact</div>
                    <div class="rp-ai-text">${a.weather_impact || 'No data'}</div>

                    <div class="rp-ai-section-label">🛣️ Route Recommendation</div>
                    <div class="rp-ai-text">${a.recommendation || 'Stay on current route'}</div>`;

            if (a.risk_factors && a.risk_factors.length) {
                html += `<div class="rp-ai-section-label">⚠️ Risk Factors</div><div class="rp-ai-tags">`;
                html += a.risk_factors.map(r => `<span class="rp-ai-tag risk">${r}</span>`).join('');
                html += '</div>';
            }

            if (a.optimization_tips && a.optimization_tips.length) {
                html += `<div class="rp-ai-section-label">💡 Optimization Tips</div><ul class="rp-ai-tips">`;
                html += a.optimization_tips.map(t => `<li>${t}</li>`).join('');
                html += '</ul>';
            }

            // Alternative routes
            if (meta.alternatives && meta.alternatives.length) {
                html += `<div class="rp-ai-section-label">🔀 Route Alternatives</div><div class="rp-ai-alts">`;
                html += meta.alternatives.map(alt => `
                    <div class="rp-ai-alt">
                        <div class="rp-ai-alt-name">${alt.name}</div>
                        <div class="rp-ai-alt-detail">${alt.distance_miles} mi · ${Math.round(alt.duration_min / 60)}h ${alt.duration_min % 60}m${alt.tolls ? ' · Tolls' : ''}</div>
                    </div>
                `).join('');
                html += '</div>';
            }

            html += `<div class="rp-ai-footer">Powered by Azure OpenAI · ${new Date(data.timestamp).toLocaleTimeString()}</div>`;
            html += '</div>';

            result.innerHTML = html;
            btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Re-analyze';
            btn.disabled = false;

        } catch (err) {
            result.innerHTML = `<div style="color:#ff5252;font-size:12px;padding:8px 0">Analysis error: ${err.message}</div>`;
            btn.disabled = false;
            btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Retry Analysis';
        }
    },

    // ── User Menu ──────────────────────────────────────────
    toggleUserMenu(e) {
        if (e) e.stopPropagation();
        const menu = document.getElementById('user-menu');
        const avatar = menu?.previousElementSibling;
        if (!menu) return;
        const isOpen = menu.classList.toggle('open');
        avatar?.classList.toggle('active', isOpen);

        // Close on outside click
        if (isOpen) {
            const close = (ev) => {
                if (!menu.contains(ev.target) && ev.target !== avatar) {
                    menu.classList.remove('open');
                    avatar?.classList.remove('active');
                    document.removeEventListener('click', close);
                }
            };
            setTimeout(() => document.addEventListener('click', close), 0);
        }
    },

    // ── Settings Panel / New Shipment ─────────────────────
    _sfCities: null,  // cached cities
    _sfOptions: null,  // cached dropdown options

    async showSettingsPanel() {
        const panel = document.getElementById('settings-panel');
        if (!panel) return;
        panel.classList.add('open');
        // Reset to menu view
        document.getElementById('settings-menu').style.display = '';
        document.getElementById('new-shipment-form').style.display = 'none';
    },

    closeSettingsPanel() {
        document.getElementById('settings-panel')?.classList.remove('open');
    },

    async openNewShipmentForm() {
        document.getElementById('settings-menu').style.display = 'none';
        const form = document.getElementById('new-shipment-form');
        form.style.display = '';

        // Load next tracking ID
        const idData = await NEXUS.api('/shipments/next-id');
        document.getElementById('sf-tracking-id').value = idData?.tracking_id || 'NXS-2026-????';

        // Load reference data if not cached
        if (!this._sfCities) {
            this._sfCities = await NEXUS.api('/reference/cities') || [];
        }
        if (!this._sfOptions) {
            this._sfOptions = await NEXUS.api('/reference/options') || {};
        }

        // Populate cargo dropdown
        const cargoSel = document.getElementById('sf-cargo');
        if (cargoSel.options.length <= 1) {
            (this._sfOptions.cargo_types || []).forEach(ct => {
                const opt = document.createElement('option');
                opt.value = ct; opt.textContent = ct;
                cargoSel.appendChild(opt);
            });
        }

        // Populate shipper / receiver
        const companies = this._sfOptions.companies || [];
        ['sf-shipper', 'sf-receiver'].forEach(id => {
            const sel = document.getElementById(id);
            if (sel.options.length <= 1) {
                companies.forEach(c => {
                    const opt = document.createElement('option');
                    opt.value = c; opt.textContent = c;
                    sel.appendChild(opt);
                });
            }
        });

        // Wire autocomplete for origin and destination
        this._wireAutocomplete('sf-origin', 'sf-origin-dropdown');
        this._wireAutocomplete('sf-dest', 'sf-dest-dropdown');

        // Reset form fields (except tracking ID)
        document.getElementById('sf-origin').value = '';
        document.getElementById('sf-dest').value = '';
        document.getElementById('sf-cargo').selectedIndex = 0;
        document.getElementById('sf-priority').value = 'medium';
        document.getElementById('sf-shipper').selectedIndex = 0;
        document.getElementById('sf-receiver').selectedIndex = 0;
        document.getElementById('sf-weight').value = '15000';
        document.getElementById('sf-pallets').value = '10';
        document.getElementById('sf-pickup-hours').value = '2';
        document.getElementById('sf-success').style.display = 'none';
        document.getElementById('sf-submit-btn').disabled = false;
        document.getElementById('sf-submit-btn').querySelector('.sf-submit-text').textContent = 'Create Shipment';
    },

    backToSettingsMenu() {
        document.getElementById('new-shipment-form').style.display = 'none';
        document.getElementById('settings-menu').style.display = '';
    },

    _wireAutocomplete(inputId, dropdownId) {
        const input = document.getElementById(inputId);
        const dropdown = document.getElementById(dropdownId);
        if (!input || !dropdown) return;

        // Remove previous listeners by cloning
        const newInput = input.cloneNode(true);
        input.parentNode.replaceChild(newInput, input);

        let highlightIdx = -1;

        const showDropdown = (items) => {
            if (!items.length) { dropdown.classList.remove('active'); return; }
            dropdown.innerHTML = items.map((c, i) =>
                `<div class="sf-dropdown-item" data-val="${c.city}, ${c.state}" data-idx="${i}">
                    <span class="sf-city-state">${c.city}</span><span class="sf-state-tag">${c.state}</span>
                </div>`
            ).join('');
            highlightIdx = -1;
            dropdown.classList.add('active');

            dropdown.querySelectorAll('.sf-dropdown-item').forEach(el => {
                el.addEventListener('mousedown', (e) => {
                    e.preventDefault();
                    newInput.value = el.dataset.val;
                    dropdown.classList.remove('active');
                });
            });
        };

        newInput.addEventListener('input', () => {
            const q = newInput.value.toLowerCase().trim();
            if (q.length < 1) { dropdown.classList.remove('active'); return; }
            const filtered = (this._sfCities || []).filter(c =>
                c.city.toLowerCase().includes(q) || c.state.toLowerCase().includes(q)
            ).slice(0, 8);
            showDropdown(filtered);
        });

        newInput.addEventListener('keydown', (e) => {
            const items = dropdown.querySelectorAll('.sf-dropdown-item');
            if (!items.length) return;
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                highlightIdx = Math.min(highlightIdx + 1, items.length - 1);
                items.forEach((el, i) => el.classList.toggle('highlighted', i === highlightIdx));
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                highlightIdx = Math.max(highlightIdx - 1, 0);
                items.forEach((el, i) => el.classList.toggle('highlighted', i === highlightIdx));
            } else if (e.key === 'Enter' && highlightIdx >= 0) {
                e.preventDefault();
                newInput.value = items[highlightIdx].dataset.val;
                dropdown.classList.remove('active');
            }
        });

        newInput.addEventListener('blur', () => {
            setTimeout(() => dropdown.classList.remove('active'), 150);
        });
    },

    async submitNewShipment(event) {
        event.preventDefault();
        const btn = document.getElementById('sf-submit-btn');
        const successDiv = document.getElementById('sf-success');
        btn.disabled = true;
        btn.querySelector('.sf-submit-text').textContent = 'Creating…';

        const payload = {
            origin: document.getElementById('sf-origin').value,
            destination: document.getElementById('sf-dest').value,
            cargo_type: document.getElementById('sf-cargo').value,
            priority: document.getElementById('sf-priority').value,
            shipper: document.getElementById('sf-shipper').value,
            receiver: document.getElementById('sf-receiver').value,
            weight_lbs: document.getElementById('sf-weight').value,
            pallet_count: document.getElementById('sf-pallets').value,
            pickup_hours: document.getElementById('sf-pickup-hours').value,
        };

        try {
            const resp = await fetch('/api/shipments', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            const data = await resp.json();

            if (resp.ok && data.success) {
                const s = data.shipment;
                successDiv.innerHTML = `✅ Shipment <b>${s.tracking_id}</b> created!<br>
                    <span style="font-size:11px;color:var(--text-muted)">
                    ${s.origin_city}, ${s.origin_state} → ${s.dest_city}, ${s.dest_state} · ${Math.round(s.distance_miles)} mi · ${s.cargo_type}
                    </span><br>
                    <span style="font-size:11px;margin-top:6px;display:inline-block;color:#00b4d8;cursor:pointer"
                          onclick="Dashboard.closeSettingsPanel(); Dashboard.loadShipments(); Dashboard.loadKPIs(); Dashboard.loadFleet();">
                    ← Back to Dashboard to see it live
                    </span>`;
                successDiv.style.display = 'block';
                btn.querySelector('.sf-submit-text').textContent = 'Created!';
            } else {
                successDiv.innerHTML = `❌ ${data.error || 'Failed to create shipment'}`;
                successDiv.style.display = 'block';
                successDiv.style.borderColor = 'rgba(255,82,82,0.25)';
                successDiv.style.background = 'rgba(255,82,82,0.1)';
                successDiv.style.color = '#ff5252';
                btn.disabled = false;
                btn.querySelector('.sf-submit-text').textContent = 'Retry';
            }
        } catch (err) {
            successDiv.innerHTML = `❌ Network error: ${err.message}`;
            successDiv.style.display = 'block';
            btn.disabled = false;
            btn.querySelector('.sf-submit-text').textContent = 'Retry';
        }
    },

    // ── AI Agents Panel ───────────────────────────────────
    async showAgentsPanel() {
        const panel = document.getElementById('agents-panel');
        if (!panel) return;
        panel.classList.add('open');

        const list = document.getElementById('agents-list');
        list.innerHTML = '<div class="skeleton" style="height:80px;margin:8px 0"></div>';

        const agents = await NEXUS.api('/agents/info');
        if (!agents) {
            list.innerHTML = '<div style="color:#8a94a6;padding:20px;text-align:center">Unable to load agent info</div>';
            return;
        }

        const icons = {
            dashboard: '📊',
            shipment_tracking: '📦',
            route_optimization: '🗺️',
            driver_voice: '🎤',
            notification: '🔔',
        };
        const descriptions = {
            dashboard: 'Aggregates fleet-wide KPIs, shipment analytics, and performance trends for the control tower.',
            shipment_tracking: 'Provides real-time shipment visibility, ETA predictions, delay detection, and exception alerts.',
            route_optimization: 'Plans optimal routes using live weather and traffic data, suggests alternates when conditions change.',
            driver_voice: 'Enables hands-free voice interaction for drivers — intent classification, routing, and natural language responses.',
            notification: 'Proactively alerts stakeholders of delays, arrivals, and exceptions. Manages escalation policies.',
        };

        list.innerHTML = agents.map(a => {
            const icon = icons[a.name] || '🤖';
            const desc = descriptions[a.name] || a.description || '';
            const subs = (a.subscriptions || []).map(s =>
                `<span class="agent-sub-tag">${s.replace(/_/g, ' ')}</span>`
            ).join('');
            return `
                <div class="agent-card">
                    <div class="agent-card-header">
                        <div class="agent-card-name">${icon} ${a.name.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</div>
                        <div class="agent-card-status">● Active</div>
                    </div>
                    <div class="agent-card-desc">${NEXUS.utils.esc(desc)}</div>
                    ${subs ? `<div class="agent-card-subs">${subs}</div>` : ''}
                </div>`;
        }).join('');
    },

    closeAgentsPanel() {
        document.getElementById('agents-panel')?.classList.remove('open');
    },

    // ── Shift Briefing ────────────────────────────────────
    showShiftBriefing() {
        const panel = document.getElementById('briefing-panel');
        if (!panel) return;
        panel.classList.add('open');
    },

    closeShiftBriefing() {
        document.getElementById('briefing-panel')?.classList.remove('open');
    },

    async generateShiftBriefing() {
        const btn = document.getElementById('gen-briefing-btn');
        const content = document.getElementById('briefing-content');
        if (!content) return;

        // Show loading state
        if (btn) { btn.disabled = true; btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Generating…'; }
        content.innerHTML = `
            <div style="padding:20px;text-align:center">
                <div class="skeleton" style="height:24px;width:60%;margin:0 auto 16px"></div>
                <div class="skeleton" style="height:16px;width:80%;margin:0 auto 8px"></div>
                <div class="skeleton" style="height:16px;width:70%;margin:0 auto 8px"></div>
                <div class="skeleton" style="height:60px;width:100%;margin:16px auto 8px"></div>
                <div class="skeleton" style="height:60px;width:100%;margin:8px auto"></div>
            </div>`;

        const data = await NEXUS.getShiftBriefing();

        if (!data || !data.briefing) {
            content.innerHTML = '<div style="color:#ff5252;padding:20px;text-align:center">Failed to generate briefing. Try again.</div>';
            if (btn) { btn.disabled = false; btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Retry'; }
            return;
        }

        const b = data.briefing;
        const statusColors = { green: '#00e676', yellow: '#ffab00', red: '#ff5252' };
        const statusColor = statusColors[b.overall_status] || '#ffab00';

        const criticalHtml = (b.critical_actions || []).map(a =>
            `<div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:8px">
                <span style="color:#ff5252;font-size:14px;flex-shrink:0">🚨</span>
                <span style="font-size:12px;color:var(--text-primary);line-height:1.5">${NEXUS.utils.esc(a)}</span>
            </div>`
        ).join('');

        const riskHtml = (b.risk_watch || []).map(r =>
            `<div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:8px">
                <span style="color:#ffab00;font-size:14px;flex-shrink:0">⚠️</span>
                <span style="font-size:12px;color:var(--text-secondary);line-height:1.5">${NEXUS.utils.esc(r)}</span>
            </div>`
        ).join('');

        const shipHtml = (b.high_priority_shipments || []).map(s =>
            `<div style="display:flex;gap:8px;align-items:center;margin-bottom:6px;padding:6px 10px;background:rgba(255,255,255,0.03);border-radius:8px;border:1px solid rgba(255,255,255,0.06)">
                <span style="font-family:JetBrains Mono;font-size:11px;color:var(--accent-cyan);font-weight:600;flex-shrink:0">${NEXUS.utils.esc(s.tracking_id)}</span>
                <span style="font-size:11px;color:var(--text-secondary)">${NEXUS.utils.esc(s.note)}</span>
            </div>`
        ).join('');

        content.innerHTML = `
            <div style="margin-bottom:20px">
                <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px">
                    <div style="width:10px;height:10px;border-radius:50%;background:${statusColor};box-shadow:0 0 8px ${statusColor}80"></div>
                    <div style="font-size:16px;font-weight:700;color:var(--text-primary);line-height:1.3">${NEXUS.utils.esc(b.headline)}</div>
                </div>
                <div style="font-size:13px;color:var(--text-secondary);line-height:1.6;margin-bottom:16px">${NEXUS.utils.esc(b.summary)}</div>
            </div>

            ${criticalHtml ? `
            <div style="margin-bottom:18px">
                <div style="font-size:12px;font-weight:600;color:#ff5252;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:10px">🔴 Critical Actions</div>
                ${criticalHtml}
            </div>` : ''}

            ${riskHtml ? `
            <div style="margin-bottom:18px">
                <div style="font-size:12px;font-weight:600;color:#ffab00;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:10px">🟡 Risk Watch</div>
                ${riskHtml}
            </div>` : ''}

            ${shipHtml ? `
            <div style="margin-bottom:18px">
                <div style="font-size:12px;font-weight:600;color:var(--accent-cyan);text-transform:uppercase;letter-spacing:0.5px;margin-bottom:10px">📦 Priority Shipments</div>
                ${shipHtml}
            </div>` : ''}

            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:16px">
                <div style="padding:10px 12px;background:rgba(0,230,118,0.06);border:1px solid rgba(0,230,118,0.15);border-radius:8px">
                    <div style="font-size:10px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px">Performance</div>
                    <div style="font-size:11px;color:var(--text-secondary);line-height:1.5">${NEXUS.utils.esc(b.performance_note)}</div>
                </div>
                <div style="padding:10px 12px;background:rgba(0,180,216,0.06);border:1px solid rgba(0,180,216,0.15);border-radius:8px">
                    <div style="font-size:10px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px">Drivers</div>
                    <div style="font-size:11px;color:var(--text-secondary);line-height:1.5">${NEXUS.utils.esc(b.driver_note)}</div>
                </div>
            </div>

            <div style="font-size:10px;color:var(--text-muted);text-align:center;padding-top:8px;border-top:1px solid rgba(255,255,255,0.06)">
                Generated by NEXUS AI  •  ${new Date(data.generated_at).toLocaleString()}
            </div>

            <div style="text-align:center;margin-top:16px">
                <button class="rp-ai-trigger-btn" onclick="Dashboard.generateShiftBriefing()" style="font-size:11px;padding:6px 16px">
                    <span class="rp-ai-sparkle">✦</span> Regenerate
                </button>
            </div>
        `;
    },

    // ── Notification Triage ───────────────────────────────
    async triageNotifications() {
        const btn = document.getElementById('triage-btn');
        const resultDiv = document.getElementById('notif-triage-result');
        if (!resultDiv) return;

        // Show loading
        if (btn) { btn.disabled = true; btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> Analyzing…'; }
        resultDiv.style.display = 'block';
        resultDiv.innerHTML = `
            <div style="padding:14px 16px">
                <div class="skeleton" style="height:16px;width:70%;margin-bottom:8px"></div>
                <div class="skeleton" style="height:12px;width:90%;margin-bottom:6px"></div>
                <div class="skeleton" style="height:12px;width:60%"></div>
            </div>`;

        const data = await NEXUS.getNotificationTriage();

        if (btn) { btn.disabled = false; btn.innerHTML = '<span class="rp-ai-sparkle">✦</span> AI Triage'; }

        if (!data || !data.triage) {
            resultDiv.innerHTML = '<div style="color:#ff5252;padding:14px 16px;font-size:12px">Triage failed. Try again.</div>';
            return;
        }

        const t = data.triage;
        const severityColors = { critical: '#ff5252', warning: '#ffab00', info: '#00b4d8' };

        const groupsHtml = (t.groups || []).map(g => {
            const gc = severityColors[g.severity] || '#8a94a6';
            return `<div style="display:flex;gap:8px;align-items:flex-start;margin-bottom:6px">
                <div style="width:6px;height:6px;border-radius:50%;background:${gc};margin-top:5px;flex-shrink:0"></div>
                <div>
                    <span style="font-size:11px;font-weight:600;color:var(--text-primary)">${NEXUS.utils.esc(g.label)}</span>
                    <span style="font-size:11px;color:var(--text-muted)"> (${g.count})</span>
                    <div style="font-size:10px;color:var(--text-secondary);margin-top:2px">${NEXUS.utils.esc(g.details)}</div>
                </div>
            </div>`;
        }).join('');

        const actionsHtml = (t.recommended_actions || []).map((a, i) => {
            const isFirst = i === 0;
            return `<div style="display:flex;gap:6px;align-items:flex-start;margin-bottom:4px">
                <span style="font-size:10px;color:${isFirst ? '#ff5252' : 'var(--text-muted)'};flex-shrink:0;font-weight:600">${i + 1}.</span>
                <span style="font-size:10px;color:${isFirst ? 'var(--text-primary)' : 'var(--text-secondary)'};line-height:1.4;${isFirst ? 'font-weight:500' : ''}">${NEXUS.utils.esc(a)}</span>
            </div>`;
        }).join('');

        resultDiv.innerHTML = `
            <div style="padding:14px 16px;border-bottom:1px solid rgba(255,255,255,0.06);background:rgba(123,47,247,0.04)">
                <div style="font-size:13px;font-weight:700;color:var(--text-primary);margin-bottom:6px">${NEXUS.utils.esc(t.headline)}</div>
                <div style="display:flex;gap:10px;margin-bottom:10px">
                    <span style="font-size:10px;padding:2px 8px;border-radius:4px;background:rgba(255,82,82,0.15);color:#ff5252;font-weight:600">${t.critical_count} critical</span>
                    <span style="font-size:10px;padding:2px 8px;border-radius:4px;background:rgba(255,171,0,0.15);color:#ffab00;font-weight:600">${t.warning_count} warnings</span>
                    <span style="font-size:10px;padding:2px 8px;border-radius:4px;background:rgba(0,180,216,0.15);color:#00b4d8;font-weight:600">${t.info_count} info</span>
                </div>
                <div style="font-size:11px;color:var(--text-secondary);line-height:1.5;margin-bottom:10px">${NEXUS.utils.esc(t.summary)}</div>
                ${groupsHtml ? `<div style="margin-bottom:10px">${groupsHtml}</div>` : ''}
                ${actionsHtml ? `
                    <div style="font-size:10px;font-weight:600;color:var(--accent-cyan);text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px">Recommended Actions</div>
                    ${actionsHtml}
                ` : ''}
                <div style="font-size:9px;color:var(--text-muted);margin-top:8px;text-align:right">
                    NEXUS AI Triage • ${new Date(data.generated_at).toLocaleString()}
                </div>
            </div>
        `;
    },
};

document.addEventListener('DOMContentLoaded', () => Dashboard.init());
