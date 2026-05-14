/**
 * AI员工功能模块
 */

const AIEmployeeModule = {
    apiBase: 'http://localhost:8000/api',
    token: localStorage.getItem('token'),

    init() {
        console.log('AI员工模块初始化');
        this.loadEmployees();
    },

    async apiRequest(url, options = {}) {
        const headers = { 'Content-Type': 'application/json', ...options.headers };
        if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
        const response = await fetch(`${this.apiBase}${url}`, { ...options, headers });
        if (!response.ok) throw new Error((await response.json()).detail || '请求失败');
        return response.json();
    },

    async loadEmployees() {
        try {
            const employees = await this.apiRequest('/ai-employees');
            this.renderEmployees(employees);
        } catch (error) {
            console.error('加载员工失败:', error);
        }
    },

    renderEmployees(employees) {
        const container = document.getElementById('ai-employees-list');
        if (!container) return;

        container.innerHTML = employees.map(emp => `
            <div class="employee-card bg-white p-4 rounded-lg shadow-sm">
                <div class="flex items-start justify-between mb-3">
                    <div class="flex items-center space-x-3">
                        <div class="w-12 h-12 rounded-full bg-green-100 flex items-center justify-center text-green-600 font-bold">
                            ${emp.name.charAt(0)}
                        </div>
                        <div>
                            <h4 class="font-medium">${emp.name}</h4>
                            <p class="text-sm text-gray-500">${emp.position}</p>
                            <span class="badge badge-${emp.status}">${emp.status}</span>
                        </div>
                    </div>
                    <div class="text-right">
                        <div class="text-2xl font-bold text-blue-600">${emp.performance_score.toFixed(1)}</div>
                        <div class="text-xs text-gray-500">绩效评分</div>
                    </div>
                </div>
                <div class="grid grid-cols-3 gap-2 text-sm mb-3">
                    <div>
                        <div class="text-gray-500">完成任务</div>
                        <div class="font-medium">${emp.total_tasks_completed}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">当前任务</div>
                        <div class="font-medium">${emp.current_task_count}</div>
                    </div>
                    <div>
                        <div class="text-gray-500">工作时长</div>
                        <div class="font-medium">${emp.total_working_hours.toFixed(1)}h</div>
                    </div>
                </div>
                <div class="flex space-x-2">
                    <button onclick="AIEmployeeModule.assignTask(${emp.id})" class="btn btn-sm btn-primary">分配任务</button>
                    <button onclick="AIEmployeeModule.viewTasks(${emp.id})" class="btn btn-sm">查看任务</button>
                    <button onclick="AIEmployeeModule.generateReport(${emp.id})" class="btn btn-sm">生成报告</button>
                </div>
            </div>
        `).join('');
    },

    assignTask(employeeId) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>分配任务</h3>
                        <button onclick="AIEmployeeModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <form id="task-form">
                            <div class="form-group">
                                <label>任务标题</label>
                                <input type="text" name="title" required class="form-input">
                            </div>
                            <div class="form-group">
                                <label>任务类型</label>
                                <select name="task_type" required class="form-select">
                                    <option value="data_analysis">数据分析</option>
                                    <option value="content_creation">内容创作</option>
                                    <option value="customer_support">客户支持</option>
                                    <option value="report_generation">报告生成</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>优先级</label>
                                <select name="priority" class="form-select">
                                    <option value="low">低</option>
                                    <option value="medium" selected>中</option>
                                    <option value="high">高</option>
                                    <option value="urgent">紧急</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>任务描述</label>
                                <textarea name="description" class="form-textarea" rows="4"></textarea>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button onclick="AIEmployeeModule.closeModal()" class="btn btn-secondary">取消</button>
                        <button onclick="AIEmployeeModule.submitTask(${employeeId})" class="btn btn-primary">分配</button>
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async submitTask(employeeId) {
        const form = document.getElementById('task-form');
        const data = Object.fromEntries(new FormData(form));
        data.employee_id = employeeId;

        try {
            await this.apiRequest(`/ai-employees/${employeeId}/tasks`, {
                method: 'POST',
                body: JSON.stringify(data)
            });
            this.closeModal();
            alert('任务分配成功');
            this.loadEmployees();
        } catch (error) {
            alert('分配失败: ' + error.message);
        }
    },

    async viewTasks(employeeId) {
        try {
            const tasks = await this.apiRequest(`/ai-employees/${employeeId}/tasks`);
            this.renderTasks(tasks);
        } catch (error) {
            alert('加载任务失败');
        }
    },

    renderTasks(tasks) {
        const html = `
            <div class="modal-overlay">
                <div class="modal-content" style="max-width: 800px;">
                    <div class="modal-header">
                        <h3>员工任务</h3>
                        <button onclick="AIEmployeeModule.closeModal()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                        ${tasks.map(task => `
                            <div class="task-item p-3 border-b">
                                <div class="flex justify-between items-start">
                                    <div class="flex-1">
                                        <h5 class="font-medium">${task.title}</h5>
                                        <p class="text-sm text-gray-500">${task.task_type}</p>
                                    </div>
                                    <div class="text-right">
                                        <span class="badge badge-${task.status}">${task.status}</span>
                                        <span class="badge badge-${task.priority}">${task.priority}</span>
                                    </div>
                                </div>
                                <div class="mt-2">
                                    <div class="w-full bg-gray-200 rounded-full h-2">
                                        <div class="bg-blue-600 h-2 rounded-full" style="width: ${task.progress_percentage}%"></div>
                                    </div>
                                    <p class="text-xs text-gray-500 mt-1">${task.progress_percentage}% 完成</p>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', html);
    },

    async generateReport(employeeId) {
        try {
            await this.apiRequest(`/ai-employees/${employeeId}/reports`, {
                method: 'POST',
                body: JSON.stringify({
                    employee_id: employeeId,
                    title: `${new Date().toLocaleDateString()} 工作报告`,
                    report_type: 'daily'
                })
            });
            alert('报告生成成功');
        } catch (error) {
            alert('生成报告失败');
        }
    },

    closeModal() {
        document.querySelectorAll('.modal-overlay').forEach(m => m.remove());
    }
};

window.AIEmployeeModule = AIEmployeeModule;
