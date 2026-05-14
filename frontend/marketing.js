/**
 * 图获客功能模块
 * 提供微信客户管理、营销活动和数据分析功能
 */

const MarketingModule = {
    // API基础URL
    apiBase: 'http://localhost:8000/api',

    // 当前登录token
    token: localStorage.getItem('token'),

    // 初始化模块
    init() {
        console.log('图获客模块初始化');
        this.loadCustomers();
        this.loadTags();
        this.setupEventListeners();
    },

    // API请求助手
    async apiRequest(url, options = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        const response = await fetch(`${this.apiBase}${url}`, {
            ...options,
            headers
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '请求失败');
        }

        return response.json();
    },

    // 加载客户列表
    async loadCustomers(filters = {}) {
        try {
            const params = new URLSearchParams(filters);
            const customers = await this.apiRequest(`/wechat/customers?${params}`);
            this.renderCustomers(customers);
        } catch (error) {
            console.error('加载客户失败:', error);
            this.showError('加载客户列表失败');
        }
    },

    // 渲染客户列表
    renderCustomers(customers) {
        const container = document.getElementById('customers-list');
        if (!container) return;

        if (customers.length === 0) {
            container.innerHTML = '<p class="text-center text-gray-500">暂无客户数据</p>';
            return;
        }

        container.innerHTML = customers.map(customer => `
            <div class="customer-card bg-white p-4 rounded-lg shadow-sm border hover:shadow-md transition">
                <div class="flex items-start justify-between">
                    <div class="flex items-center space-x-3">
                        <div class="avatar">
                            <div class="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold">
                                ${customer.nickname.charAt(0)}
                            </div>
                        </div>
                        <div>
                            <h3 class="font-medium text-gray-900">${customer.nickname}</h3>
                            <p class="text-sm text-gray-500">${customer.phone || '未填写电话'}</p>
                        </div>
                    </div>
                    <div class="flex items-center space-x-2">
                        <span class="rating-badge rating-${customer.rating.toLowerCase()}">
                            ${customer.rating}级
                        </span>
                        <button onclick="MarketingModule.editCustomer(${customer.id})"
                                class="btn-icon">
                            ✏️
                        </button>
                    </div>
                </div>
                <div class="mt-3 grid grid-cols-3 gap-2 text-sm">
                    <div>
                        <span class="text-gray-500">互动:</span>
                        <span class="font-medium">${customer.total_interactions}</span>
                    </div>
                    <div>
                        <span class="text-gray-500">购买:</span>
                        <span class="font-medium">${customer.total_purchases}</span>
                    </div>
                    <div>
                        <span class="text-gray-500">消费:</span>
                        <span class="font-medium">¥${customer.total_amount.toFixed(2)}</span>
                    </div>
                </div>
            </div>
        `).join('');
    },

    // 显示创建客户对话框
    showCreateCustomerDialog() {
        const html = `
            <div class="modal-overlay" id="create-customer-modal">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>添加新客户</h3>
                        <button onclick="MarketingModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="customer-form">
                            <div class="form-group">
                                <label>昵称 *</label>
                                <input type="text" name="nickname" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>微信号</label>
                                <input type="text" name="wechat_id" class="form-input">
                            </div>
                            <div class="form-group">
                                <label>电话</label>
                                <input type="tel" name="phone" class="form-input">
                            </div>
                            <div class="form-group">
                                <label>客户评级</label>
                                <select name="rating" class="form-select">
                                    <option value="A">A级 - 高价值</option>
                                    <option value="B">B级 - 中等价值</option>
                                    <option value="C" selected>C级 - 普通</option>
                                    <option value="D">D级 - 低价值</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>备注</label>
                                <textarea name="notes" class="form-textarea" rows="3"></textarea>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="MarketingModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="MarketingModule.saveCustomer()" class="btn btn-primary">保存</button>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', html);
    },

    // 保存客户
    async saveCustomer() {
        const form = document.getElementById('customer-form');
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        try {
            await this.apiRequest('/wechat/customers', {
                method: 'POST',
                body: JSON.stringify(data)
            });

            this.closeModal();
            this.showSuccess('客户添加成功');
            this.loadCustomers();
        } catch (error) {
            this.showError(error.message);
        }
    },

    // 加载标签
    async loadTags() {
        try {
            const tags = await this.apiRequest('/wechat/tags');
            this.renderTags(tags);
        } catch (error) {
            console.error('加载标签失败:', error);
        }
    },

    // 渲染标签
    renderTags(tags) {
        const container = document.getElementById('tags-list');
        if (!container) return;

        container.innerHTML = tags.map(tag => `
            <div class="tag-item" style="border-left: 3px solid ${tag.color}">
                <div class="flex items-center justify-between">
                    <div>
                        <span class="font-medium">${tag.name}</span>
                        <span class="text-sm text-gray-500 ml-2">${tag.category || '未分类'}</span>
                    </div>
                    <span class="badge">${tag.customer_count} 人</span>
                </div>
            </div>
        `).join('');
    },

    // 创建营销活动
    showCreateCampaignDialog() {
        const html = `
            <div class="modal-overlay" id="create-campaign-modal">
                <div class="modal-content" style="max-width: 600px;">
                    <div class="modal-header">
                        <h3>创建营销活动</h3>
                        <button onclick="MarketingModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="campaign-form">
                            <div class="form-group">
                                <label>活动名称 *</label>
                                <input type="text" name="name" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>活动类型 *</label>
                                <select name="campaign_type" required class="form-select">
                                    <option value="mass_message">群发消息</option>
                                    <option value="template_message">模板消息</option>
                                    <option value="targeted_promotion">定向推广</option>
                                    <option value="coupon_distribution">优惠券发放</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>消息内容</label>
                                <textarea name="message_template" class="form-textarea" rows="4"
                                    placeholder="输入发送给客户的消息内容..."></textarea>
                            </div>
                            <div class="form-group">
                                <label>计划发送时间</label>
                                <input type="datetime-local" name="scheduled_at" class="form-input">
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="MarketingModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="MarketingModule.saveCampaign()" class="btn btn-primary">创建活动</button>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', html);
    },

    // 保存营销活动
    async saveCampaign() {
        const form = document.getElementById('campaign-form');
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        try {
            await this.apiRequest('/marketing/campaigns', {
                method: 'POST',
                body: JSON.stringify(data)
            });

            this.closeModal();
            this.showSuccess('营销活动创建成功');
            this.loadCampaigns();
        } catch (error) {
            this.showError(error.message);
        }
    },

    // 加载营销活动列表
    async loadCampaigns() {
        try {
            const campaigns = await this.apiRequest('/marketing/campaigns');
            this.renderCampaigns(campaigns);
        } catch (error) {
            console.error('加载活动失败:', error);
        }
    },

    // 渲染营销活动
    renderCampaigns(campaigns) {
        const container = document.getElementById('campaigns-list');
        if (!container) return;

        container.innerHTML = campaigns.map(campaign => `
            <div class="campaign-card bg-white p-4 rounded-lg shadow-sm">
                <div class="flex items-start justify-between mb-3">
                    <div>
                        <h4 class="font-medium">${campaign.name}</h4>
                        <span class="status-badge status-${campaign.status}">${campaign.status}</span>
                    </div>
                    <button onclick="MarketingModule.launchCampaign(${campaign.id})"
                            class="btn btn-sm btn-primary"
                            ${campaign.status !== 'draft' ? 'disabled' : ''}>
                        发起活动
                    </button>
                </div>
                <div class="grid grid-cols-4 gap-2 text-sm">
                    <div>
                        <div class="text-gray-500">目标</div>
                        <div class="font-medium">${campaign.target_count}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">已发送</div>
                        <div class="font-medium">${campaign.sent_count}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">转化</div>
                        <div class="font-medium">${campaign.conversion_count}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">转化率</div>
                        <div class="font-medium">${(campaign.conversion_rate * 100).toFixed(1)}%</div>
                    </div>
                </div>
            </div>
        `).join('');
    },

    // 发起营销活动
    async launchCampaign(campaignId) {
        if (!confirm('确定要发起这个营销活动吗？')) return;

        try {
            const result = await this.apiRequest(`/marketing/campaigns/${campaignId}/launch`, {
                method: 'POST'
            });

            this.showSuccess(result.message);
            this.loadCampaigns();
        } catch (error) {
            this.showError(error.message);
        }
    },

    // 设置事件监听
    setupEventListeners() {
        // 筛选客户
        const ratingFilter = document.getElementById('rating-filter');
        if (ratingFilter) {
            ratingFilter.addEventListener('change', (e) => {
                this.loadCustomers({ rating: e.target.value });
            });
        }
    },

    // 关闭模态框
    closeModal() {
        const modals = document.querySelectorAll('.modal-overlay');
        modals.forEach(modal => modal.remove());
    },

    // 显示成功消息
    showSuccess(message) {
        this.showToast(message, 'success');
    },

    // 显示错误消息
    showError(message) {
        this.showToast(message, 'error');
    },

    // 显示提示消息
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => toast.classList.add('show'), 100);
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
};

// 导出模块
window.MarketingModule = MarketingModule;
