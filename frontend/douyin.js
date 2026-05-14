/**
 * 抖音私信转化功能模块
 */

const DouyinModule = {
    apiBase: 'http://localhost:8000/api',
    token: localStorage.getItem('token'),

    init() {
        console.log('抖音模块初始化');
        this.loadAccounts();
    },

    async apiRequest(url, options = {}) {
        const headers = { 'Content-Type': 'application/json', ...options.headers };
        if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
        const response = await fetch(`${this.apiBase}${url}`, { ...options, headers });
        if (!response.ok) throw new Error((await response.json()).detail || '请求失败');
        return response.json();
    },

    async loadAccounts() {
        try {
            const accounts = await this.apiRequest('/douyin/accounts');
            this.renderAccounts(accounts);
        } catch (error) {
            console.error('加载账号失败:', error);
        }
    },

    renderAccounts(accounts) {
        const container = document.getElementById('douyin-accounts-list');
        if (!container) return;

        container.innerHTML = accounts.map(acc => `
            <div class="account-card bg-white p-4 rounded-lg shadow-sm">
                <div class="flex items-start justify-between mb-3">
                    <div class="flex items-center space-x-3">
                        <div class="w-12 h-12 rounded-full bg-black flex items-center justify-center text-white">
                            🎵
                        </div>
                        <div>
                            <h4 class="font-medium">${acc.nickname}</h4>
                            <p class="text-sm text-gray-500">${acc.platform}</p>
                        </div>
                    </div>
                    <span class="badge ${acc.auto_reply_enabled ? 'badge-success' : 'badge-gray'}">
                        自动回复: ${acc.auto_reply_enabled ? '开' : '关'}
                    </span>
                </div>
                <div class="grid grid-cols-4 gap-2 text-sm mb-3">
                    <div>
                        <div class="text-gray-500">粉丝</div>
                        <div class="font-medium">${acc.follower_count}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">私信</div>
                        <div class="font-medium">${acc.total_messages_received + acc.total_messages_sent}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">转化</div>
                        <div class="font-medium">${acc.total_conversions}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">转化率</div>
                        <div class="font-medium">${((acc.total_conversions / Math.max(acc.total_messages_received, 1)) * 100).toFixed(1)}%</div>
                    </div>
                </div>
                <div class="flex space-x-2">
                    <button onclick="DouyinModule.viewMessages(${acc.id})" class="btn btn-sm">查看私信</button>
                    <button onclick="DouyinModule.viewConversions(${acc.id})" class="btn btn-sm">转化记录</button>
                    <button onclick="DouyinModule.manageAutoReply(${acc.id})" class="btn btn-sm btn-primary">自动回复</button>
                </div>
            </div>
        `).join('');
    },

    async viewMessages(accountId) {
        try {
            const messages = await this.apiRequest(`/douyin/accounts/${accountId}/messages?limit=30`);
            this.renderMessages(messages, accountId);
        } catch (error) {
            alert('加载私信失败');
        }
    },

    renderMessages(messages, accountId) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content" style="max-width: 700px;">
                    <div class="modal-header">
                        <h3>私信列表</h3>
                        <button onclick="DouyinModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                        ${messages.map(msg => `
                            <div class="message-item p-3 border-b">
                                <div class="flex items-start space-x-3">
                                    <div class="${msg.direction === 'inbound' ? 'text-blue-600' : 'text-green-600'}">
                                        ${msg.direction === 'inbound' ? '📥' : '📤'}
                                    </div>
                                    <div class="flex-1">
                                        <div class="text-sm text-gray-500">${new Date(msg.sent_at).toLocaleString()}</div>
                                        <div class="mt-1">${msg.content}</div>
                                        ${msg.is_auto_reply ? '<span class="badge badge-sm">自动回复</span>' : ''}
                                    </div>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                    <div class="p-4 border-t">
                        <button onclick="DouyinModule.showSendMessage(${accountId})" class="btn btn-primary">发送新私信</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async viewConversions(accountId) {
        try {
            const conversions = await this.apiRequest(`/douyin/accounts/${accountId}/conversions`);
            this.renderConversions(conversions);
        } catch (error) {
            alert('加载转化记录失败');
        }
    },

    renderConversions(conversions) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>转化记录</h3>
                        <button onclick="DouyinModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                        ${conversions.map(conv => `
                            <div class="conversion-item p-3 border-b">
                                <div class="flex justify-between items-center">
                                    <div>
                                        <span class="font-medium">${conv.conversion_type}</span>
                                        ${conv.conversion_value ? `<span class="text-green-600 ml-2">¥${conv.conversion_value}</span>` : ''}
                                    </div>
                                    <span class="text-sm text-gray-500">${new Date(conv.converted_at).toLocaleDateString()}</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async manageAutoReply(accountId) {
        try {
            const rules = await this.apiRequest(`/douyin/auto-reply-rules?account_id=${accountId}`);
            this.renderAutoReplyRules(rules, accountId);
        } catch (error) {
            alert('加载自动回复规则失败');
        }
    },

    renderAutoReplyRules(rules, accountId) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content" style="max-width: 700px;">
                    <div class="modal-header">
                        <h3>自动回复规则</h3>
                        <button onclick="DouyinModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                        ${rules.map(rule => `
                            <div class="rule-item p-3 border-b">
                                <div class="flex justify-between items-center">
                                    <div>
                                        <h5 class="font-medium">${rule.name}</h5>
                                        <p class="text-sm text-gray-500">触发类型: ${rule.trigger_type}</p>
                                        <p class="text-xs text-gray-400">优先级: ${rule.priority} | 触发次数: ${rule.total_triggered}</p>
                                    </div>
                                    <div class="flex items-center space-x-2">
                                        <label class="switch">
                                            <input type="checkbox" ${rule.is_active ? 'checked' : ''}
                                                onchange="DouyinModule.toggleRule(${rule.id})">
                                            <span class="slider"></span>
                                        </label>
                                    </div>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                    <div class="p-4 border-t">
                        <button onclick="DouyinModule.createAutoReplyRule(${accountId})" class="btn btn-primary">创建新规则</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async toggleRule(ruleId) {
        try {
            await this.apiRequest(`/douyin/auto-reply-rules/${ruleId}/toggle`, {
                method: 'POST'
            });
        } catch (error) {
            alert('切换规则失败');
        }
    },

    createAutoReplyRule(accountId) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>创建自动回复规则</h3>
                        <button onclick="DouyinModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="rule-form">
                            <div class="form-group">
                                <label>规则名称</label>
                                <input type="text" name="name" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>触发类型</label>
                                <select name="trigger_type" required class="form-select">
                                    <option value="keyword">关键词</option>
                                    <option value="new_follower">新关注</option>
                                    <option value="first_message">首次私信</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>回复内容</label>
                                <textarea name="reply_content" required class="form-textarea" rows="4"></textarea>
                            </div>
                            <div class="form-group">
                                <label>优先级</label>
                                <input type="number" name="priority" value="0" class="form-input">
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="DouyinModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="DouyinModule.submitAutoReplyRule(${accountId})" class="btn btn-primary">保存</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async submitAutoReplyRule(accountId) {
        const form = document.getElementById('rule-form');
        const data = Object.fromEntries(new FormData(form));
        data.account_id = accountId;
        data.trigger_config = {}; // 简化版，实际应根据trigger_type配置

        try {
            await this.apiRequest('/douyin/auto-reply-rules', {
                method: 'POST',
                body: JSON.stringify(data)
            });
            this.closeModal();
            alert('规则创建成功');
        } catch (error) {
            alert('创建失败: ' + error.message);
        }
    },

    closeModal() {
        document.querySelectorAll('.modal-overlay').forEach(m => m.remove());
    }
};

window.DouyinModule = DouyinModule;
