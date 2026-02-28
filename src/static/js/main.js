/**
 * USB/IP Device Manager - Frontend JavaScript
 * 
 * Handles API calls and UI updates for the USB/IP device management interface.
 */

// ============================================================================
// Configuration
// ============================================================================

const API_BASE = '/api';
const REFRESH_INTERVAL = 5000; // Auto-refresh every 5 seconds

// ============================================================================
// State Management
// ============================================================================

let previousSnapshot = null;
let autoRefreshInterval = null;

// ============================================================================
// DOM Elements
// ============================================================================

const elements = {
    deviceList: document.getElementById('device-list'),
    loading: document.getElementById('loading'),
    errorMessage: document.getElementById('error-message'),
    successMessage: document.getElementById('success-message'),
    refreshBtn: document.getElementById('refresh-btn'),
    noDevices: document.getElementById('no-devices'),
    deviceTable: document.getElementById('device-table'),
    statusText: document.getElementById('status-text'),
    statusIndicator: document.getElementById('status-indicator'),
    connectionsContainer: document.getElementById('connections-container')
};

// ============================================================================
// API Functions
// ============================================================================

async function fetchDevices() {
    const resp = await fetch(`${API_BASE}/devices`);
    return resp.json();
}

async function bindDevice(busid) {
    const resp = await fetch(`${API_BASE}/bind`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ busid })
    });
    return resp.json();
}

async function unbindDevice(busid) {
    const resp = await fetch(`${API_BASE}/unbind`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ busid })
    });
    return resp.json();
}

// ============================================================================
// Snapshot & Diff Logic
// ============================================================================

function snapshot(data) {
    // Normalize ordering for comparison
    const sortFn = (a, b) => (a.busid || '') > (b.busid || '') ? 1 : -1;
    return JSON.stringify({
        devices: (data.devices || []).sort(sortFn),
        connections: (data.connections || []).sort((a, b) => (a.remote_ip > b.remote_ip ? 1 : -1))
    });
}

function hasChanged(data) {
    const current = snapshot(data);
    if (current !== previousSnapshot) {
        previousSnapshot = current;
        return true;
    }
    return false;
}

// ============================================================================
// UI Helpers
// ============================================================================

function showLoading() {
    elements.loading.classList.remove('hidden');
    elements.deviceTable.style.opacity = '0.5';
}

function hideLoading() {
    elements.loading.classList.add('hidden');
    elements.deviceTable.style.opacity = '1';
}

function showError(message) {
    elements.errorMessage.textContent = message;
    elements.errorMessage.classList.remove('hidden');
    setTimeout(() => elements.errorMessage.classList.add('hidden'), 5000);
}

function showSuccess(message) {
    elements.successMessage.textContent = message;
    elements.successMessage.classList.remove('hidden');
    setTimeout(() => elements.successMessage.classList.add('hidden'), 3000);
}

function updateStatus(status, type = 'success') {
    elements.statusText.textContent = status;
    elements.statusIndicator.className = `status-indicator status-${type}`;
}

// ============================================================================
// Device / Connection Renderers
// ============================================================================

function createDeviceRow(device) {
    const row = document.createElement('tr');

    row.innerHTML = `
        <td>${device.busid}</td>
        <td>${device.vid_pid}</td>
        <td>${device.description}</td>
        <td>
            <span class="badge ${device.state === 'Shared' ? 'badge-success' : 'badge-secondary'}">
                ${device.state}
            </span>
        </td>
        <td>
            ${device.remote_attached ? '<span class="badge badge-info">Remote Attached</span>' : ''}
        </td>
    `;

    const actionCell = document.createElement('td');
    const btn = document.createElement('button');

    if (device.state === 'Shared') {
        btn.textContent = 'Unbind';
        btn.className = 'btn btn-danger btn-sm';
        btn.onclick = () => handleUnbind(device.busid);
    } else {
        btn.textContent = 'Bind';
        btn.className = 'btn btn-success btn-sm';
        btn.onclick = () => handleBind(device.busid);
    }

    actionCell.appendChild(btn);
    row.appendChild(actionCell);

    return row;
}

function renderDevices(data) {
    const { devices } = data;

    elements.deviceList.innerHTML = '';

    if (!devices || devices.length === 0) {
        elements.deviceTable.classList.add('hidden');
        elements.noDevices.classList.remove('hidden');
        updateStatus('No devices found', 'error');
        return;
    }

    elements.deviceTable.classList.remove('hidden');
    elements.noDevices.classList.add('hidden');

    devices.forEach(device => {
        elements.deviceList.appendChild(createDeviceRow(device));
    });

    updateStatus(`${devices.length} device(s) found`, 'success');
}

function createConnectionCard(conn) {
    const card = document.createElement('div');
    card.className = 'connection-card';

    card.innerHTML = `
        <div class="connection-ip">📡 ${conn.remote_ip}</div>
        <div class="connection-details">
            <div>State: <span class="connection-state">${conn.state}</span></div>
            <div>Remote Port: ${conn.remote_port}</div>
            <div>Local: ${conn.local_addr}</div>
        </div>
    `;

    return card;
}

function renderConnections(data) {
    const { connections } = data;
    elements.connectionsContainer.innerHTML = '';

    if (!connections || connections.length === 0) {
        elements.connectionsContainer.innerHTML = '<p class="no-connections">No remote clients connected</p>';
        return;
    }

    connections.forEach(conn =>
        elements.connectionsContainer.appendChild(createConnectionCard(conn))
    );
}

// ============================================================================
// Handlers
// ============================================================================

async function handleBind(busid) {
    try {
        updateStatus('Binding device...', 'loading');
        const result = await bindDevice(busid);
        showSuccess(result.message);
        await refreshState(); // only redraw if changed
    } catch (e) {
        showError(e.message);
        updateStatus('Ready', 'success');
    }
}

async function handleUnbind(busid) {
    try {
        updateStatus('Unbinding device...', 'loading');
        const result = await unbindDevice(busid);
        showSuccess(result.message);
        await refreshState();
    } catch (e) {
        showError(e.message);
        updateStatus('Ready', 'success');
    }
}

async function refreshState() {
    try {
        const data = await fetchDevices();
        if (hasChanged(data)) {
            renderDevices(data);
            renderConnections(data);
        }
    } catch (e) {
        showError('Failed to refresh: ' + e.message);
    }
}

// ============================================================================
// Initialization
// ============================================================================

function init() {
    console.log('Initializing USB/IP Device Manager Frontend');

    elements.refreshBtn.addEventListener('click', refreshState);

    // Start auto-refresh
    refreshState(); // initial
    autoRefreshInterval = setInterval(refreshState, REFRESH_INTERVAL);
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
