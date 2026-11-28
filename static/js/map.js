/**
 * ═══════════════════════════════════════════════════════════
 *  NEXUS — Map Module (Leaflet + Azure Maps)
 *  Interactive fleet map with truck markers, routes, popups
 * ═══════════════════════════════════════════════════════════
 */

const NexusMap = {
    map: null,
    markers: {},
    routeLayer: null,
    cityLayer: null,
    markerCluster: null,
    basemapLayer: null,
    attributionControl: null,
    _basemapAttribution: '',
    _basemapRequestId: 0,
    _basemapTimer: null,

    // Major US cities for map labels
    _cities: [
        ["New York", "NY", 40.7128, -74.0060],
        ["Los Angeles", "CA", 34.0522, -118.2437],
        ["Chicago", "IL", 41.8781, -87.6298],
        ["Houston", "TX", 29.7604, -95.3698],
        ["Phoenix", "AZ", 33.4484, -112.0740],
        ["Philadelphia", "PA", 39.9526, -75.1652],
        ["Dallas", "TX", 32.7767, -96.7970],
        ["San Francisco", "CA", 37.7749, -122.4194],
        ["Seattle", "WA", 47.6062, -122.3321],
        ["Denver", "CO", 39.7392, -104.9903],
        ["Boston", "MA", 42.3601, -71.0589],
        ["Atlanta", "GA", 33.7490, -84.3880],
        ["Miami", "FL", 25.7617, -80.1918],
        ["Minneapolis", "MN", 44.9778, -93.2650],
        ["Nashville", "TN", 36.1627, -86.7816],
        ["Detroit", "MI", 42.3314, -83.0458],
        ["Portland", "OR", 45.5152, -122.6784],
        ["Las Vegas", "NV", 36.1699, -115.1398],
        ["Kansas City", "MO", 39.0997, -94.5786],
        ["Salt Lake City", "UT", 40.7608, -111.8910],
        ["St. Louis", "MO", 38.6270, -90.1994],
        ["Tampa", "FL", 27.9506, -82.4572],
        ["Orlando", "FL", 28.5383, -81.3792],
    ],

    init(containerId = 'map') {
        const el = document.getElementById(containerId);
        if (!el) return;

        this.map = L.map(containerId, {
            center: [39.5, -98.5],   // Center of US
            zoom: 5,
            minZoom: 2,
            maxZoom: 19,
            maxBounds: [[-85.05112878, -180], [85.05112878, 180]],
            maxBoundsViscosity: 1,
            zoomControl: false,
            attributionControl: false,
        });

        // Same-origin tile proxy: the Azure Maps key stays on the server.
        this.basemapLayer = L.tileLayer('/api/maps/tiles/{z}/{x}/{y}.png', {
            maxZoom: 19,
            tileSize: 256,
            noWrap: true,
            updateWhenIdle: true,
            keepBuffer: 2,
        });
        this.basemapLayer.on('loading', () => { this._tileFailed = false; });
        this.basemapLayer.on('tileerror', () => {
            this._tileFailed = true;
            this._setBasemapStatus('Azure Maps tiles could not load. Check server connectivity, credentials, or quota.', true);
        });
        this.basemapLayer.on('load', () => {
            if (!this._tileFailed) this._setBasemapStatus('');
        });

        // Zoom control
        L.control.zoom({ position: 'bottomright' }).addTo(this.map);

        // Azure requires viewport-specific copyright attribution.
        this.attributionControl = L.control.attribution({ position: 'bottomright', prefix: '' })
            .addAttribution('© <a href="https://www.microsoft.com/maps/product/terms.html" target="_blank" rel="noopener noreferrer">Microsoft</a>')
            .addTo(this.map);

        const statusControl = L.control({ position: 'bottomleft' });
        statusControl.onAdd = () => {
            const box = L.DomUtil.create('div', 'basemap-status');
            box.setAttribute('role', 'status');
            this._basemapStatus = box;
            this._basemapStatusText = L.DomUtil.create('span', '', box);
            this._basemapRetry = L.DomUtil.create('button', '', box);
            this._basemapRetry.type = 'button';
            this._basemapRetry.textContent = 'Retry map';
            this._basemapRetry.addEventListener('click', () => this._refreshBasemap(true));
            L.DomEvent.disableClickPropagation(box);
            L.DomEvent.disableScrollPropagation(box);
            return box;
        };
        statusControl.addTo(this.map);
        this.map.on('moveend', () => {
            // Invalidate pending requests immediately; debounce viewport changes.
            this._basemapRequestId++;
            clearTimeout(this._basemapTimer);
            this._basemapTimer = setTimeout(() => this._refreshBasemap(), 200);
        });
        this._refreshBasemap();

        // Route overlay layer
        this.routeLayer = L.layerGroup().addTo(this.map);

        // City labels layer
        this.cityLayer = L.layerGroup().addTo(this.map);
        this._renderCityLabels();

        // Show/hide city labels based on zoom
        this.map.on('zoomend', () => {
            const z = this.map.getZoom();
            if (z <= 8) {
                if (!this.map.hasLayer(this.cityLayer)) this.map.addLayer(this.cityLayer);
            } else {
                // At very high zoom, hide labels (tile layer shows its own)
                if (this.map.hasLayer(this.cityLayer)) this.map.removeLayer(this.cityLayer);
            }
        });

        return this;
    },

    _setBasemapStatus(message, retry = false) {
        this._basemapStatus.hidden = !message;
        this._basemapStatusText.textContent = message;
        this._basemapRetry.hidden = !retry;
    },

    async _refreshBasemap(retry = false) {
        const requestId = ++this._basemapRequestId;
        const bounds = this.map.getBounds();
        const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
        const params = new URLSearchParams({
            zoom: this.map.getZoom(),
            bounds: [
                clamp(bounds.getWest(), -180, 180), clamp(bounds.getSouth(), -90, 90),
                clamp(bounds.getEast(), -180, 180), clamp(bounds.getNorth(), -90, 90),
            ].join(','),
        });
        if (!this.map.hasLayer(this.basemapLayer) || retry) {
            this._setBasemapStatus('Loading Azure Maps…');
        }
        try {
            const response = await fetch(`/api/maps/attribution?${params}`, { cache: 'no-store' });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'Azure Maps is unavailable.');
            if (!Array.isArray(data.copyrights) || !data.copyrights.length ||
                !data.copyrights.every(item => typeof item === 'string' && item.trim())) {
                throw new Error('Azure Maps attribution is unavailable.');
            }
            if (requestId !== this._basemapRequestId) return;

            // Leaflet accepts HTML: escape provider text before displaying it.
            const text = document.createElement('span');
            text.textContent = data.copyrights.join(' | ');
            if (this._basemapAttribution) this.attributionControl.removeAttribution(this._basemapAttribution);
            this._basemapAttribution = text.innerHTML;
            this.attributionControl.addAttribution(this._basemapAttribution);
            if (!this.map.hasLayer(this.basemapLayer)) this.basemapLayer.addTo(this.map);
            else if (retry) this.basemapLayer.redraw();
        } catch (error) {
            if (requestId !== this._basemapRequestId) return;
            // Do not render tiles without the required attribution or silently
            // switch to another provider. Fleet overlays remain available.
            if (this.map.hasLayer(this.basemapLayer)) this.map.removeLayer(this.basemapLayer);
            const message = error instanceof SyntaxError
                ? 'Map service is unavailable. Restart the app and reload this page.'
                : error.message;
            this._setBasemapStatus(message, true);
        }
    },

    // ── City Labels ───────────────────────────────────────
    _renderCityLabels() {
        this._cities.forEach(([city, state, lat, lng]) => {
            const icon = L.divIcon({
                html: `<div class="city-label">
                    <span class="city-dot"></span>
                    <span class="city-name">${city}</span>
                </div>`,
                className: 'city-label-icon',
                iconSize: [0, 0],
                iconAnchor: [0, 4],
            });
            L.marker([lat, lng], { icon, interactive: false, pane: 'overlayPane' })
                .addTo(this.cityLayer);
        });
    },

    // ── Fleet Markers ─────────────────────────────────────
    updateFleet(fleet) {
        // Remove old markers not in fleet
        const currentIds = new Set(fleet.map(f => f.shipment_id));
        Object.keys(this.markers).forEach(id => {
            if (!currentIds.has(id)) {
                this.map.removeLayer(this.markers[id]);
                delete this.markers[id];
            }
        });

        fleet.forEach(truck => {
            if (!truck.lat || !truck.lng) return;
            const id = truck.shipment_id;

            if (this.markers[id]) {
                this.markers[id].setLatLng([truck.lat, truck.lng]);
                this.markers[id].setPopupContent(this._popupContent(truck));
            } else {
                const icon = this._truckIcon(truck.status);
                const marker = L.marker([truck.lat, truck.lng], { icon })
                    .addTo(this.map)
                    .bindPopup(this._popupContent(truck), {
                        className: 'nexus-popup',
                        maxWidth: 280,
                    });

                marker.on('click', () => {
                    if (typeof Dashboard !== 'undefined') {
                        Dashboard.selectShipment(id);
                    }
                });

                this.markers[id] = marker;
            }
        });
    },

    _truckIcon(status) {
        const colors = {
            in_transit: '#00b4d8', picked_up: '#00f5d4',
            delayed: '#ffab00', exception: '#ff5252',
            delivered: '#00e676', pending: '#8a94a6',
            cancelled: '#78909c',
        };
        const color = colors[status] || '#00b4d8';
        const svg = `
            <svg width="32" height="32" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
                <circle cx="16" cy="16" r="14" fill="${color}" fill-opacity="0.2" stroke="${color}" stroke-width="2"/>
                <circle cx="16" cy="16" r="6" fill="${color}"/>
                <circle cx="16" cy="16" r="3" fill="white"/>
            </svg>`;
        return L.divIcon({
            html: svg,
            className: 'truck-marker',
            iconSize: [32, 32],
            iconAnchor: [16, 16],
            popupAnchor: [0, -18],
        });
    },

    _popupContent(truck) {
        return `
            <div style="font-family:Inter,sans-serif;font-size:12px;color:#e8ecf1;min-width:200px">
                <div style="font-weight:800;color:${NEXUS.utils.statusColor(truck.status)};font-size:14px;margin-bottom:4px">
                    ${truck.shipment_id}
                </div>
                <div style="color:#8a94a6;margin-bottom:8px">
                    ${NEXUS.utils.statusLabel(truck.status)}
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
                    <div><span style="color:#5a6478;font-size:10px">FROM</span><br>${truck.origin}</div>
                    <div><span style="color:#5a6478;font-size:10px">TO</span><br>${truck.destination}</div>
                    <div><span style="color:#5a6478;font-size:10px">DRIVER</span><br>${truck.driver}</div>
                    <div><span style="color:#5a6478;font-size:10px">SPEED</span><br>${truck.speed || 0} mph</div>
                    <div><span style="color:#5a6478;font-size:10px">CARGO</span><br>${truck.cargo}</div>
                    <div><span style="color:#5a6478;font-size:10px">PROGRESS</span><br>${truck.progress?.toFixed(1) || 0}%</div>
                </div>
            </div>`;
    },

    // ── Route Display ─────────────────────────────────────
    showRoute(routeData, shipment) {
        this.clearRoute();
        if (!routeData || !routeData.route || !routeData.route.points) return;

        const points = routeData.route.points.map(p => [p.lat, p.lng]);
        if (points.length < 2) return;

        // ── Area corridor glow (wide translucent band behind the route) ──
        L.polyline(points, {
            color: '#00b4d8',
            weight: 28,
            opacity: 0.08,
            lineCap: 'round',
            lineJoin: 'round',
        }).addTo(this.routeLayer);

        L.polyline(points, {
            color: '#00b4d8',
            weight: 16,
            opacity: 0.15,
            lineCap: 'round',
            lineJoin: 'round',
        }).addTo(this.routeLayer);

        // ── Main route line ──
        L.polyline(points, {
            color: '#00b4d8',
            weight: 3,
            opacity: 0.85,
            dashArray: '8, 8',
        }).addTo(this.routeLayer);

        // ── Origin & Destination markers + area labels ──
        if (shipment) {
            // Origin marker (green)
            const originIcon = L.divIcon({
                html: `<div class="route-endpoint origin-pulse">
                    <div class="endpoint-dot" style="background:#00e676"></div>
                    <div class="endpoint-ring" style="border-color:#00e676"></div>
                </div>`,
                className: 'route-endpoint-icon', iconSize: [24, 24], iconAnchor: [12, 12],
            });
            L.marker([shipment.origin_lat, shipment.origin_lng], { icon: originIcon })
                .bindPopup(`<b>Origin:</b> ${shipment.origin_city}, ${shipment.origin_state}`)
                .addTo(this.routeLayer);

            // Origin city label
            const originLabelIcon = L.divIcon({
                html: `<div class="route-city-label origin-label">${shipment.origin_city}, ${shipment.origin_state}</div>`,
                className: 'route-label-icon',
                iconSize: [0, 0],
                iconAnchor: [0, -16],
            });
            L.marker([shipment.origin_lat, shipment.origin_lng], { icon: originLabelIcon, interactive: false })
                .addTo(this.routeLayer);

            // Destination marker (red)
            const destIcon = L.divIcon({
                html: `<div class="route-endpoint dest-pulse">
                    <div class="endpoint-dot" style="background:#ff5252"></div>
                    <div class="endpoint-ring" style="border-color:#ff5252"></div>
                </div>`,
                className: 'route-endpoint-icon', iconSize: [24, 24], iconAnchor: [12, 12],
            });
            L.marker([shipment.dest_lat, shipment.dest_lng], { icon: destIcon })
                .bindPopup(`<b>Destination:</b> ${shipment.dest_city}, ${shipment.dest_state}`)
                .addTo(this.routeLayer);

            // Destination city label
            const destLabelIcon = L.divIcon({
                html: `<div class="route-city-label dest-label">${shipment.dest_city}, ${shipment.dest_state}</div>`,
                className: 'route-label-icon',
                iconSize: [0, 0],
                iconAnchor: [0, -16],
            });
            L.marker([shipment.dest_lat, shipment.dest_lng], { icon: destLabelIcon, interactive: false })
                .addTo(this.routeLayer);

            // ── Area Selection indicator ──
            const routeBounds = L.polyline(points).getBounds();
            L.rectangle(routeBounds.pad(0.15), {
                color: '#00b4d8',
                weight: 1.5,
                opacity: 0.55,
                fillColor: '#00b4d8',
                fillOpacity: 0.08,
                dashArray: '6, 4',
                interactive: false,
            }).addTo(this.routeLayer);
        }

        // Fit bounds — account for detail panel (520px) on right
        const routeLine = L.polyline(points);
        const panelWidth = document.querySelector('.detail-panel.open') ? 520 : 0;
        this.map.fitBounds(routeLine.getBounds().pad(0.15), {
            paddingTopLeft: [60, 60],
            paddingBottomRight: [panelWidth + 60, 60],
            maxZoom: 8,
            animate: true,
        });
    },

    clearRoute() {
        this.routeLayer.clearLayers();
    },

    // ── Focus ─────────────────────────────────────────────
    focusShipment(shipmentId) {
        const marker = this.markers[shipmentId];
        if (marker) {
            this.map.setView(marker.getLatLng(), 8, { animate: true });
            marker.openPopup();
        }
    },

    resetView() {
        this.map.setView([39.5, -98.5], 5, { animate: true });
        this.clearRoute();
    },
};
