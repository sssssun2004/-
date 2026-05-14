/**
 * 数字人功能模块
 */

const DigitalHumanModule = {
    apiBase: 'http://localhost:8000/api',
    token: localStorage.getItem('token'),
    currentSessionId: null,

    init() {
        console.log('数字人模块初始化');
        this.loadDigitalHumans();
    },

    async apiRequest(url, options = {}) {
        const headers = { 'Content-Type': 'application/json', ...options.headers };
        if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
        const response = await fetch(`${this.apiBase}${url}`, { ...options, headers });
        if (!response.ok) throw new Error((await response.json()).detail || '请求失败');
        return response.json();
    },

    async loadDigitalHumans() {
        try {
            const avatars = await this.apiRequest('/digital-humans');
            this.renderDigitalHumans(avatars);
        } catch (error) {
            console.error('加载数字人失败:', error);
        }
    },

    renderDigitalHumans(avatars) {
        const container = document.getElementById('digital-humans-list');
        if (!container) return;

        container.innerHTML = avatars.map(avatar => `
            <div class="avatar-card bg-white p-4 rounded-lg shadow-sm">
                <div class="text-center mb-3">
                    <div class="w-20 h-20 mx-auto rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-white text-2xl">
                        ${avatar.name.charAt(0)}
                    </div>
                    <h4 class="mt-2 font-medium">${avatar.name}</h4>
                    <p class="text-sm text-gray-500">${avatar.avatar_type}</p>
                </div>
                <div class="grid grid-cols-2 gap-2 text-sm mb-3">
                    <div>
                        <div class="text-gray-500">对话</div>
                        <div class="font-medium">${avatar.total_conversations}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">视频</div>
                        <div class="font-medium">${avatar.total_videos_generated}</div>
                    </div>
                </div>
                <div class="flex space-x-2">
                    <button onclick="DigitalHumanModule.startChat(${avatar.id}, '${avatar.name}')" class="btn btn-sm btn-primary flex-1">聊天</button>
                    <button onclick="DigitalHumanModule.generateVideo(${avatar.id})" class="btn btn-sm flex-1">生成视频</button>
                </div>
            </div>
        `).join('');
    },

    startChat(avatarId, name) {
        const html = `
            <div class="modal-overlay" id="chat-modal">
                <div class="modal-content" style="max-width: 600px; height: 80vh; display: flex; flex-direction: column;">
                    <div class="modal-header">
                        <h3>与 ${name} 对话</h3>
                        <button onclick="DigitalHumanModule.closeModal()">&times;</button>
                    </div>
                    <div class="flex-1 overflow-y-auto p-4 bg-gray-50" id="chat-messages"></div>
                    <div class="p-4 border-t">
                        <div class="flex space-x-2">
                            <input type="text" id="chat-input" class="form-input flex-1"
                                placeholder="输入消息..." onkeypress="if(event.key==='Enter') DigitalHumanModule.sendMessage(${avatarId})">
                            <button onclick="DigitalHumanModule.sendMessage(${avatarId})" class="btn btn-primary">发送</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async sendMessage(avatarId) {
        const input = document.getElementById('chat-input');
        const message = input.value.trim();
        if (!message) return;

        // 显示用户消息
        this.addMessageToChat('user', message);
        input.value = '';

        try {
            const response = await this.apiRequest(`/digital-humans/${avatarId}/chat`, {
                method: 'POST',
                body: JSON.stringify({
                    message,
                    session_id: this.currentSessionId
                })
            });

            this.currentSessionId = response.session_id;
            this.addMessageToChat('assistant', response.message);
        } catch (error) {
            this.addMessageToChat('system', '发送失败: ' + error.message);
        }
    },

    addMessageToChat(role, content) {
        const container = document.getElementById('chat-messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message message-${role} mb-3`;
        messageDiv.innerHTML = `
            <div class="${role === 'user' ? 'text-right' : 'text-left'}">
                <div class="inline-block px-4 py-2 rounded-lg ${
                    role === 'user' ? 'bg-blue-500 text-white' : 'bg-white text-gray-800'
                }">
                    ${content}
                </div>
            </div>
        `;
        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;
    },

    generateVideo(avatarId) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>生成数字人视频</h3>
                        <button onclick="DigitalHumanModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="video-form">
                            <div class="form-group">
                                <label>视频标题</label>
                                <input type="text" name="title" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>视频脚本</label>
                                <textarea name="script" required class="form-textarea" rows="6"
                                    placeholder="输入数字人要说的内容..."></textarea>
                            </div>
                            <div class="form-group">
                                <label>视频质量</label>
                                <select name="quality" class="form-select">
                                    <option value="sd">标清 480p</option>
                                    <option value="hd" selected>高清 720p</option>
                                    <option value="fhd">全高清 1080p</option>
                                </select>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="DigitalHumanModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="DigitalHumanModule.submitVideoGeneration(${avatarId})" class="btn btn-primary">生成视频</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async submitVideoGeneration(avatarId) {
        const form = document.getElementById('video-form');
        const data = Object.fromEntries(new FormData(form));

        try {
            await this.apiRequest(`/digital-humans/${avatarId}/videos`, {
                method: 'POST',
                body: JSON.stringify(data)
            });
            this.closeModal();
            alert('视频生成任务已提交');
        } catch (error) {
            alert('生成失败: ' + error.message);
        }
    },

    closeModal() {
        this.currentSessionId = null;
        document.querySelectorAll('.modal-overlay').forEach(m => m.remove());
    }
};

window.DigitalHumanModule = DigitalHumanModule;
