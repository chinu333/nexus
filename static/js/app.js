/**
 * ═══════════════════════════════════════════════════════════
 *  NEXUS — Core Application Module
 *  WebSocket, utilities, global state
 * ═══════════════════════════════════════════════════════════
 */

const NEXUS = {
    state: {
        shipments: [],
        selectedShipment: null,
        kpis: {},
        fleet: [],
        notifications: [],
        notifPanelOpen: false,
    },
    socket: null,

    init() {
        this.initSocket();
        this.bindGlobalEvents();
    },

    // ── WebSocket ─────────────────────────────────────────
    initSocket() {
        if (typeof io === 'undefined') return;
        this.socket = io();
        this.socket.on('connect', () => console.log('[NEXUS] WebSocket connected'));
        this.socket.on('agent_response', (data) => {
            document.dispatchEvent(new CustomEvent('nexus:agent-response', { detail: data }));
        });
        this.socket.on('voice_response', (data) => {
            document.dispatchEvent(new CustomEvent('nexus:voice-response', { detail: data }));
        });
        this.socket.on('fleet_update', (data) => {
            document.dispatchEvent(new CustomEvent('nexus:fleet-update', { detail: data }));
        });
        this.socket.on('new_notification', (data) => {
            document.dispatchEvent(new CustomEvent('nexus:notification', { detail: data }));
        });
    },

    // ── API Helpers ───────────────────────────────────────
    async api(endpoint, options = {}) {
        const url = `/api${endpoint}`;
        const opts = {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        };
        if (opts.body && typeof opts.body === 'object') {
            opts.body = JSON.stringify(opts.body);
        }
        try {
            const resp = await fetch(url, opts);
            return await resp.json();
        } catch (err) {
            console.error(`[NEXUS] API error: ${endpoint}`, err);
            return null;
        }
    },

    async getShipments(params = {}) {
        const qs = new URLSearchParams(params).toString();
        return this.api(`/shipments${qs ? '?' + qs : ''}`);
    },

    async getShipment(id) {
        return this.api(`/shipments/${id}`);
    },

    async getShipmentETA(id) {
        return this.api(`/shipments/${id}/eta`);
    },

    async getShipmentRoute(id) {
        return this.api(`/shipments/${id}/route`);
    },

    async getWeather(shipmentId) {
        return this.api(`/weather/current?shipment_id=${shipmentId}`);
    },

    async getWeatherAlongRoute(shipmentId, points = 5) {
        return this.api(`/weather/route/${shipmentId}?points=${points}`);
    },

    async getKPIs() {
        return this.api('/dashboard/kpis');
    },

    async getFleet() {
        return this.api('/dashboard/fleet');
    },

    async getNotifications(unread = false) {
        return this.api(`/notifications?unread=${unread}`);
    },

    async getNotifCount() {
        return this.api('/notifications/count');
    },

    async acknowledgeNotif(id) {
        return this.api(`/notifications/${id}/acknowledge`, { method: 'POST' });
    },

    async getShiftBriefing() {
        return this.api('/dashboard/shift-briefing');
    },

    async getNotificationTriage() {
        return this.api('/notifications/triage');
    },

    async askAgent(query, context = {}) {
        return this.api('/agents/query', {
            method: 'POST',
            body: { query, context },
        });
    },

    async voiceCommand(text, shipmentId = null) {
        return this.api('/voice/command', {
            method: 'POST',
            body: { text, shipment_id: shipmentId },
        });
    },

    // ── Global Events ─────────────────────────────────────
    bindGlobalEvents() {
        // Notification bell
        document.addEventListener('click', (e) => {
            const btn = e.target.closest('#notif-btn');
            if (btn) {
                this.toggleNotifPanel();
            }
        });

        // Close overlays on Escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeDetailPanel();
                this.closeNotifPanel();
                // Close user menu
                const um = document.getElementById('user-menu');
                if (um) { um.classList.remove('open'); um.previousElementSibling?.classList.remove('active'); }
                if (typeof Dashboard !== 'undefined') {
                    Dashboard.closeAgentsPanel();
                    Dashboard.closeRoutePlanner();
                    Dashboard.closeSettingsPanel();
                    Dashboard.closeShiftBriefing();
                }
            }
        });

        // Overlay click
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('detail-overlay')) {
                this.closeDetailPanel();
            }
        });
    },

    toggleNotifPanel() {
        const panel = document.querySelector('.notif-panel');
        if (!panel) return;
        this.state.notifPanelOpen = !this.state.notifPanelOpen;
        panel.classList.toggle('open', this.state.notifPanelOpen);
        if (this.state.notifPanelOpen) {
            this.loadNotifications();
        }
    },

    closeNotifPanel() {
        const panel = document.querySelector('.notif-panel');
        if (panel) panel.classList.remove('open');
        this.state.notifPanelOpen = false;
    },

    async loadNotifications() {
        const notifs = await this.getNotifications();
        if (!notifs) return;
        this.state.notifications = notifs;
        this.renderNotifications(notifs);
    },

    renderNotifications(notifs) {
        const list = document.querySelector('.notif-list');
        if (!list) return;

        const iconMap = {
            delay: { icon: '⏱', cls: 'delay' },
            exception: { icon: '⚠', cls: 'exception' },
            arrival: { icon: '✓', cls: 'status' },
            departure: { icon: '→', cls: 'location' },
            status_change: { icon: '🔄', cls: 'status' },
            weather: { icon: '☁', cls: 'weather' },
            traffic: { icon: '🚗', cls: 'location' },
            system: { icon: '⚙', cls: 'system' },
        };

        // Ensure newest notifications appear first
        const sorted = [...notifs].sort((a, b) => {
            return new Date(b.created_at || 0) - new Date(a.created_at || 0);
        });

        list.innerHTML = sorted.map(n => {
            const ic = iconMap[n.type] || iconMap.system;
            const unread = !n.acknowledged ? 'unread' : '';
            const crit = n.severity === 'critical' ? 'critical' : '';
            const time = n.created_at ? NEXUS.utils.timeAgo(n.created_at) : '';
            return `
                <div class="notif-item ${unread} ${crit}" data-id="${n.id}" onclick="NEXUS.onNotifClick(${n.id}, '${n.shipment_id || ''}')">
                    <div class="notif-icon event-icon ${ic.cls}">${ic.icon}</div>
                    <div class="notif-content">
                        <div class="notif-title">${NEXUS.utils.esc(n.title)}</div>
                        <div class="notif-msg">${NEXUS.utils.esc(n.message)}</div>
                        <div class="notif-time">${time}</div>
                    </div>
                </div>`;
        }).join('');
    },

    async onNotifClick(id, shipmentId) {
        await this.acknowledgeNotif(id);
        this.updateNotifBadge();
        if (shipmentId && typeof Dashboard !== 'undefined') {
            Dashboard.selectShipment(shipmentId);
        }
    },

    async updateNotifBadge() {
        const data = await this.getNotifCount();
        const badge = document.querySelector('#notif-badge');
        if (badge && data) {
            badge.textContent = data.unread || 0;
            badge.style.display = data.unread > 0 ? 'flex' : 'none';
        }
    },

    openDetailPanel() {
        document.querySelector('.detail-overlay')?.classList.add('open');
        document.querySelector('.detail-panel')?.classList.add('open');
    },

    closeDetailPanel() {
        document.querySelector('.detail-overlay')?.classList.remove('open');
        document.querySelector('.detail-panel')?.classList.remove('open');
        this.state.selectedShipment = null;
    },

    // ── Utility Helpers ───────────────────────────────────
    utils: {
        esc(str) {
            if (!str) return '';
            const div = document.createElement('div');
            div.textContent = str;
            return div.innerHTML;
        },

        timeAgo(iso) {
            const diff = (Date.now() - new Date(iso).getTime()) / 1000;
            if (diff < 60) return 'just now';
            if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
            if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
            return `${Math.floor(diff / 86400)}d ago`;
        },

        formatDate(iso) {
            if (!iso) return '—';
            return new Date(iso).toLocaleString('en-US', {
                month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
            });
        },

        statusLabel(s) {
            return (s || '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        },

        statusColor(s) {
            const map = {
                in_transit: '#00b4d8', delivered: '#00e676', delayed: '#ffab00',
                exception: '#ff5252', scheduled: '#5a6478', picked_up: '#00f5d4'
            };
            return map[s] || '#8a94a6';
        },

        numberFmt(n) {
            if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
            return n?.toLocaleString() || '0';
        },
    },
};

document.addEventListener('DOMContentLoaded', () => NEXUS.init());
