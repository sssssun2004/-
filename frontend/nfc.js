/**
 * NFC碰一碰功能模块
 * 提供NFC设备管理和互动记录追踪
 */

const NFCModule = {
    apiBase: 'http://localhost:8000/api',
    token: localStorage.getItem('token'),

    init() {
        console.log('NFC模块初始化');
        this.loadDevices();
    },

    async apiRequest(url, options = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };
        if (this.token) headers['Authorization'] = `Bearer ${this.token}`;

        const response = await fetch(`${this.apiBase}${url}`, { ...options, headers });
        if (!response.ok) throw new Error((await response.json()).detail || '请求失败');
        return response.json();
    },

    async loadDevices() {
        try {
            const devices = await this.apiRequest('/nfc/devices');
            this.renderDevices(devices);
        } catch (error) {
            console.error('加载设备失败:', error);
        }
    },

    renderDevices(devices) {
        const container = document.getElementById('nfc-devices-list');
        if (!container) return;

        container.innerHTML = devices.map(device => `
            <div class="device-card bg-white p-4 rounded-lg shadow-sm">
                <div class="flex items-start justify-between">
                    <div>
                        <h4 class="font-medium">${device.name}</h4>
                        <p class="text-sm text-gray-500">${device.device_type}</p>
                        <p class="text-xs text-gray-400">UID: ${device.nfc_uid}</p>
                    </div>
                    <span class="${device.is_active ? 'badge-success' : 'badge-gray'}">
                        ${device.is_active ? '启用' : '停用'}
                    </span>
                </div>
                <div class="mt-3 grid grid-cols-3 gap-2 text-sm">
                    <div>
                        <div class="text-gray-500">总碰触</div>
                        <div class="font-medium">${device.total_taps}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">唯一用户</div>
                        <div class="font-medium">${device.unique_users}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">位置</div>
                        <div class="font-medium text-xs">${device.location_name || '未设置'}</div>
                    </div>
                </div>
                <div class="mt-3 flex space-x-2">
                    <button onclick="NFCModule.viewTaps(${device.id})" class="btn btn-sm">查看记录</button>
                    <button onclick="NFCModule.configActions(${device.id})" class="btn btn-sm">配置动作</button>
                </div>
            </div>
        `).join('');
    },

    showCreateDeviceDialog() {
        const html = `
            <div class="modal-overlay" id="create-device-modal">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>添加NFC设备</h3>
                        <button onclick="NFCModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="device-form">
                            <div class="form-group">
                                <label>设备名称 *</label>
                                <input type="text" name="name" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>设备类型 *</label>
                                <select name="device_type" required class="form-select">
                                    <option value="card">NFC卡片</option>
                                    <option value="tag">NFC标签</option>
                                    <option value="sticker">NFC贴纸</option>
                                    <option value="poster">NFC海报</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>NFC UID *</label>
                                <input type="text" name="nfc_uid" required class="form-input"
                                    placeholder="设备唯一标识符">
                            </div>
                            <div class="form-group">
                                <label>位置名称</label>
                                <input type="text" name="location_name" class="form-input">
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="NFCModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="NFCModule.saveDevice()" class="btn btn-primary">保存</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async saveDevice() {
        const form = document.getElementById('device-form');
        const data = Object.fromEntries(new FormData(form));

        try {
            await this.apiRequest('/nfc/devices', {
                method: 'POST',
                body: JSON.stringify(data)
            });
            this.closeModal();
            this.showSuccess('设备添加成功');
            this.loadDevices();
        } catch (error) {
            this.showError(error.message);
        }
    },

    async viewTaps(deviceId) {
        try {
            const taps = await this.apiRequest(`/nfc/devices/${deviceId}/taps`);
            this.renderTaps(taps);
        } catch (error) {
            this.showError('加载记录失败');
        }
    },

    renderTaps(taps) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content" style="max-width: 700px;">
                    <div class="modal-header">
                        <h3>碰触记录</h3>
                        <button onclick="NFCModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                        ${taps.map(tap => `
                            <div class="tap-record p-3 border-b">
                                <div class="flex justify-between items-center">
                                    <div>
                                        <span class="font-medium">客户ID: ${tap.customer_id || '未识别'}</span>
                                        <span class="text-sm text-gray-500 ml-3">${new Date(tap.tap_time).toLocaleString()}</span>
                                    </div>
                                    <span class="badge">${tap.action_taken || '无动作'}</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    closeModal() {
        document.querySelectorAll('.modal-overlay').forEach(m => m.remove());
    },

    showSuccess(msg) {
        alert(msg); // 简化版，实际应使用toast
    },

    showError(msg) {
        alert('错误: ' + msg);
    }
};

window.NFCModule = NFCModule;
