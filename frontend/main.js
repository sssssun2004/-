        // ======================
        // API配置和工具函数
        // ======================
        const API_BASE_URL = 'http://localhost:8000';
        let authToken = localStorage.getItem('authToken');

        // API请求封装
        async function apiRequest(url, options = {}) {
            const headers = {
                'Content-Type': 'application/json',
                ...options.headers
            };

            if (authToken) {
                headers['Authorization'] = `Bearer ${authToken}`;
            }

            try {
                const response = await fetch(`${API_BASE_URL}${url}`, {
                    ...options,
                    headers
                });

                if (!response.ok) {
                    if (response.status === 401) {
                        // Token过期，提示用户后再跳转登录
                        showNotification('登录已过期，请重新登录', 'error');
                        setTimeout(() => logout(), 1500);
                        throw new Error('认证过期，请重新登录');
                    }
                    const error = await response.json();
                    throw new Error(error.detail || '请求失败');
                }

                return await response.json();
            } catch (error) {
                console.error('API请求错误:', error);
                throw error;
            }
        }

        // ======================
        // 登录和认证
        // ======================
        async function login() {
            const username = document.getElementById('login-username').value;
            const password = document.getElementById('login-password').value;

            try {
                const response = await apiRequest('/api/auth/login', {
                    method: 'POST',
                    body: JSON.stringify({ username, password })
                });

                authToken = response.access_token;
                localStorage.setItem('authToken', authToken);

                document.getElementById('login-page').style.display = 'none';
                document.getElementById('main-app').style.display = 'block';

                // 加载用户信息和数据
                await loadUserInfo();
                await refreshDashboard();

                showNotification('登录成功！欢迎使用NeuralFlow AI管理平台');
            } catch (error) {
                showNotification(error.message || '登录失败', 'error');
            }
        }

        async function loadUserInfo() {
            try {
                const user = await apiRequest('/api/auth/me');
                document.querySelector('.user-name').textContent = user.username;
                document.querySelector('.user-avatar').textContent = user.username[0].toUpperCase();
            } catch (error) {
                console.error('获取用户信息失败:', error);
                // 静默失败，不影响主流程
            }
        }

        function logout() {
            authToken = null;
            localStorage.removeItem('authToken');
            document.getElementById('main-app').style.display = 'none';
            document.getElementById('login-page').style.display = 'flex';
            showNotification('已退出系统', 'info');
        }

        // ======================
        // 仪表板数据加载
        // ======================
        async function refreshDashboard() {
            try {
                const systemInfo = await apiRequest('/api/system/info');

                // 更新统计卡片
                document.getElementById('model-count').textContent = systemInfo.counts.models;
                document.getElementById('task-count').textContent = systemInfo.counts.tasks;
                document.getElementById('deployment-count').textContent = systemInfo.counts.deployments;
                if (document.getElementById('workflow-count'))
                    document.getElementById('workflow-count').textContent = systemInfo.counts.workflows || 0;

                // 更新活跃指标
                if (document.getElementById('active-tasks'))
                    document.getElementById('active-tasks').textContent = systemInfo.active.tasks;
                if (document.getElementById('active-deploys'))
                    document.getElementById('active-deploys').textContent = systemInfo.active.deployments;

                // 更新API状态
                const apiStatus = document.getElementById('api-status');
                if (systemInfo.system_health.api === 'healthy') {
                    apiStatus.textContent = '在线';
                    apiStatus.classList.add('bg-success');
                }
            } catch (error) {
                showNotification('仪表板刷新失败: ' + error.message, 'error');
            }
        }

        // ======================
        // 模型管理
        // ======================
        async function loadModels() {
            try {
                const models = await apiRequest('/api/models');
                const container = document.getElementById('models-container');

                if (models.length === 0) {
                    container.innerHTML = `
                        <div style="grid-column: 1/-1; text-align: center; padding: 40px;">
                            <p style="color: var(--gray-600); font-size: 16px;">还没有模型，点击"新建模型"开始创建</p>
                        </div>
                    `;
                    return;
                }

                container.innerHTML = models.map(model => `
                    <div class="model-card">
                        <div class="model-header">
                            <div>
                                <div class="model-title">${model.name}</div>
                                <div class="model-type">${model.framework} · ${model.model_type}</div>
                            </div>
                            <div class="model-status ${model.status}">${getStatusText(model.status)}</div>
                        </div>
                        <div class="model-description">
                            ${model.description || '暂无描述'}
                        </div>
                        <div class="model-meta">
                            <div class="meta-item">
                                <i class="fas fa-calendar"></i>
                                <span>${formatDate(model.created_at)}</span>
                            </div>
                        </div>
                        ${model.accuracy ? `
                            <div class="model-accuracy">
                                <div class="accuracy-value">${(model.accuracy * 100).toFixed(1)}%</div>
                                <div class="accuracy-label">准确率</div>
                            </div>
                        ` : ''}
                        <div class="model-actions">
                            ${model.status === 'trained' || model.status === 'deployed' ? `
                                <button class="btn-sm btn-primary-sm" onclick="deployModelById(${model.id})">
                                    <i class="fas fa-rocket"></i>
                                    部署
                                </button>
                            ` : ''}
                            ${model.status === 'draft' ? `
                                <button class="btn-sm btn-primary-sm" onclick="startTrainingForModel(${model.id})">
                                    <i class="fas fa-play"></i>
                                    开始训练
                                </button>
                            ` : ''}
                            <button class="btn-sm btn-outline-sm" onclick="deleteModelById(${model.id})">
                                <i class="fas fa-trash"></i>
                                删除
                            </button>
                        </div>
                    </div>
                `).join('');

            } catch (error) {
                showNotification('加载模型失败: ' + error.message, 'error');
            }
        }

        async function createModel() {
            document.getElementById('model-name-input').value = '';
            document.getElementById('model-desc-input').value = '';
            document.getElementById('model-framework-input').value = 'pytorch';
            document.getElementById('model-type-input').value = 'classification';
            document.getElementById('create-model-modal').style.display = 'flex';
        }

        function closeCreateModelModal() {
            document.getElementById('create-model-modal').style.display = 'none';
        }

        async function submitCreateModel() {
            const name = document.getElementById('model-name-input').value.trim();
            if (!name) { showNotification('请输入模型名称', 'error'); return; }
            const description = document.getElementById('model-desc-input').value.trim();
            const framework = document.getElementById('model-framework-input').value;
            const modelType = document.getElementById('model-type-input').value;
            closeCreateModelModal();
            try {
                await apiRequest('/api/models', {
                    method: 'POST',
                    body: JSON.stringify({ name, description, framework, model_type: modelType, gpu_required: false })
                });
                showNotification('模型创建成功！', 'success');
                showSection('models');
                await loadModels();
            } catch (error) {
                showNotification('创建模型失败: ' + error.message, 'error');
            }
        }

        async function deleteModelById(modelId) {
            // 先检查是否有运行中的部署
            try {
                const deployments = await apiRequest('/api/deployments');
                const active = deployments.filter(d => d.model_id === modelId && (d.status === 'running' || d.status === 'pending'));
                if (active.length > 0) {
                    showNotification(`该模型有 ${active.length} 个运行中的部署，请先停止后再删除`, 'error');
                    return;
                }
            } catch(e) {}
            showConfirm('删除模型', '确定要删除这个模型吗？此操作不可撤销。', async () => {
                try {
                    await apiRequest(`/api/models/${modelId}`, {method: 'DELETE'});
                    showNotification('模型已删除', 'success');
                    await loadModels();
                    await refreshDashboard();
                } catch (error) {
                    showNotification('删除失败: ' + error.message, 'error');
                }
            });
        }

        let pendingTrainModelId = null;

        async function startTrainingForModel(modelId) {
            pendingTrainModelId = modelId;
            document.getElementById('task-name-input').value = '';
            document.getElementById('task-epochs-input').value = '10';
            document.getElementById('task-gpu-input').value = '1';
            document.getElementById('task-algorithm-input').value = 'random_forest';
            document.getElementById('task-builtin-dataset').value = 'iris';
            document.getElementById('task-dataset-input').value = '';
            document.getElementById('dataset-upload-status').innerHTML = '';
            document.getElementById('create-task-modal').style.display = 'flex';
        }

        function closeCreateTaskModal() {
            document.getElementById('create-task-modal').style.display = 'none';
            pendingTrainModelId = null;
        }

        async function submitCreateTask() {
            // ── 1. 读取表单基本参数并做非空校验
            const taskName = document.getElementById('task-name-input').value.trim();
            if (!taskName) { showNotification('请输入任务名称', 'error'); return; }
            const epochs = parseInt(document.getElementById('task-epochs-input').value) || 10;
            const gpuCount = parseInt(document.getElementById('task-gpu-input').value);
            // pendingTrainModelId 由调用本函数前的 openCreateTaskModal(modelId) 设置
            const trainModelId = pendingTrainModelId;
            const fileInput = document.getElementById('task-dataset-input');
            const statusEl = document.getElementById('dataset-upload-status');

            let datasetPath = null;  // 若用户选择了CSV则保存后端返回的服务端路径

            // ── 2. 若用户选择了CSV文件，先上传到后端 /api/datasets/upload
            //       注意：文件上传必须使用 FormData + multipart/form-data，
            //       不能用 JSON，因此不能复用 apiRequest（它默认 Content-Type: application/json）
            if (fileInput && fileInput.files.length > 0) {
                statusEl.innerHTML = '<span style="color:#6366F1;">正在上传数据集...</span>';
                const formData = new FormData();
                formData.append('file', fileInput.files[0]);
                try {
                    // 手动 fetch，浏览器自动设置 multipart boundary
                    // 使用模块级变量 authToken，与 apiRequest 保持一致
                    const res = await fetch('/api/datasets/upload', {
                        method: 'POST',
                        headers: { 'Authorization': `Bearer ${authToken}` },
                        body: formData
                    });
                    if (!res.ok) {
                        const err = await res.json();
                        statusEl.innerHTML = `<span style="color:#EF4444;">上传失败: ${err.detail}</span>`;
                        return;  // 上传失败则中止，不创建训练任务
                    }
                    const data = await res.json();
                    // 保存服务端路径，后续通过 config.dataset_path 传给训练接口
                    datasetPath = data.path;
                    statusEl.innerHTML = `<span style="color:#10B981;">已上传 ${data.rows} 条数据，${data.feature_columns.length} 个特征</span>`;
                } catch (e) {
                    statusEl.innerHTML = `<span style="color:#EF4444;">上传异常: ${e.message}</span>`;
                    return;
                }
            }

            // ── 3. 关闭弹窗后调用训练接口创建后台任务
            const algorithm = document.getElementById('task-algorithm-input').value;
            const builtinDataset = document.getElementById('task-builtin-dataset').value;
            closeCreateTaskModal();
            try {
                const cfg = { algorithm, dataset: builtinDataset };
                if (datasetPath) cfg.dataset_path = datasetPath;
                await apiRequest(`/api/models/${trainModelId}/train`, {
                    method: 'POST',
                    body: JSON.stringify({
                        name: taskName,
                        model_id: trainModelId,
                        total_epochs: epochs,
                        gpu_count: gpuCount,
                        config: cfg
                    })
                });
                showNotification('训练任务已启动！', 'success');
                // ── 4. 跳转到训练管理页并开启轮询，实时显示训练进度
                showSection('training');
                await loadTasks();
                startTrainingPolling();
            } catch (error) {
                showNotification('启动训练失败: ' + error.message, 'error');
            }
        }

        // 示例数据集下载：通过 fetch 携带 Authorization header，触发 blob 下载
        async function downloadSampleDataset() {
            const dsEl = document.getElementById('task-builtin-dataset');
            const dsName = dsEl ? dsEl.value : 'iris';
            try {
                const resp = await fetch(`/api/datasets/sample?name=${dsName}`, {
                    headers: { 'Authorization': `Bearer ${authToken}` }
                });
                if (!resp.ok) { showNotification('下载失败，请先登录', 'error'); return; }
                const blob = await resp.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `${dsName}_sample.csv`;
                a.click();
                URL.revokeObjectURL(url);
            } catch (e) {
                showNotification('下载异常: ' + e.message, 'error');
            }
        }

        // 当前待部署的模型ID
        let pendingDeployModelId = null;
        let deploymentPollingTimer = null;
        let trainingPollingTimer = null;

        async function deployModelById(modelId, suggestName) {
            pendingDeployModelId = modelId;
            document.getElementById('deploy-name').value = suggestName || '';
            document.getElementById('deploy-replicas').value = '1';
            const modal = document.getElementById('deploy-modal');
            modal.style.display = 'flex';
            // 自动聚焦名称输入框
            setTimeout(() => document.getElementById('deploy-name').focus(), 100);
        }

        function closeDeployModal() {
            document.getElementById('deploy-modal').style.display = 'none';
            pendingDeployModelId = null;
        }

        // ── 推理测试 ──────────────────────────────────────
        let currentPredictDeployId = null;

        function openPredictModal(deploymentId, deployName) {
            // ── 1. 将当前部署ID保存到模块级变量，供 submitPredict() 使用
            currentPredictDeployId = deploymentId;
            // ── 2. 初始化弹窗：显示服务名称，清空上次输入和结果
            document.getElementById('predict-deploy-name').textContent = `服务：${deployName}`;
            document.getElementById('predict-input').value = '';
            document.getElementById('predict-result').style.display = 'none';
            document.getElementById('predict-error').style.display = 'none';
            // ── 3. 根据部署名称动态显示特征提示
            let hint = '';
            const nameLower = deployName.toLowerCase();
            if (nameLower.includes('鸢尾花') || nameLower.includes('iris')) {
                hint = '提示：Iris数据集有4个特征，依次输入 sepal length, sepal width, petal length, petal width（单位 cm）\n示例：5.1, 3.5, 1.4, 0.2';
            } else if (nameLower.includes('乳腺癌') || nameLower.includes('breast')) {
                hint = '提示：Breast Cancer数据集有30个特征，依次输入 mean radius, mean texture, mean perimeter, mean area, mean smoothness 等30个特征值\n示例：17.99, 10.38, 122.8, 1001, 0.1184, 0.2776, 0.3001, 0.1471, 0.2419, 0.07871, 1.095, 0.9053, 8.589, 153.4, 0.006399, 0.04904, 0.05373, 0.01587, 0.03003, 0.006193, 25.38, 17.33, 184.6, 2019, 0.1622, 0.6656, 0.7119, 0.2654, 0.4601, 0.1189';
            } else if (nameLower.includes('葡萄酒') || nameLower.includes('wine')) {
                hint = '提示：Wine数据集有13个特征，依次输入 alcohol, malic_acid, ash, alcalinity_of_ash, magnesium, total_phenols, flavanoids, nonflavanoid_phenols, proanthocyanins, color_intensity, hue, od280/od315_of_diluted_wines, proline\n示例：13.2, 1.78, 2.14, 11.2, 100, 2.65, 2.76, 0.26, 1.28, 4.38, 1.05, 3.4, 1050';
            } else if (nameLower.includes('糖尿病') || nameLower.includes('diabetes')) {
                hint = '提示：Diabetes数据集有10个特征，依次输入 age, sex, bmi, bp, s1, s2, s3, s4, s5, s6（已标准化）\n示例：0.038, 0.050, 0.061, 0.021, -0.044, -0.034, -0.043, -0.002, 0.019, -0.017';
            } else {
                hint = '提示：请输入模型所需的特征值，多个值用逗号分隔';
            }
            document.getElementById('predict-feature-hint').textContent = hint;
            document.getElementById('predict-modal').style.display = 'flex';
            // ── 4. 延迟聚焦输入框，提升用户体验（直接打字即可输入）
            setTimeout(() => document.getElementById('predict-input').focus(), 100);
        }

        function closePredictModal() {
            document.getElementById('predict-modal').style.display = 'none';
            currentPredictDeployId = null;
        }

        async function submitPredict() {
            // ── 1. 读取并解析输入框中的特征值（逗号分隔的数字）
            const raw = document.getElementById('predict-input').value.trim();
            if (!raw) { showNotification('请输入特征值', 'error'); return; }

            // split → parseFloat → filter 过滤掉非数字项（如多余逗号产生的 NaN）
            const features = raw.split(',').map(s => parseFloat(s.trim())).filter(n => !isNaN(n));
            if (features.length === 0) { showNotification('特征值格式错误，请用逗号分隔数字', 'error'); return; }

            // ── 2. 隐藏上次的结果/错误面板，等待本次请求完成
            document.getElementById('predict-result').style.display = 'none';
            document.getElementById('predict-error').style.display = 'none';

            try {
                // ── 3. 调用 POST /api/deployments/{id}/predict 发起推理
                //       后端返回：{ prediction, confidence, probabilities, feature_names }
                const data = await apiRequest(`/api/deployments/${currentPredictDeployId}/predict`, {
                    method: 'POST',
                    body: JSON.stringify({ features })
                });

                // ── 4. 渲染预测结果：类别标签 + 置信度
                document.getElementById('predict-label').textContent = data.prediction;
                document.getElementById('predict-confidence').textContent = (data.confidence * 100).toFixed(1) + '%';

                // ── 5. 渲染各类别概率条形图
                //       最高概率类别用深紫色 #6366F1 高亮，其余用浅紫色 #A5B4FC
                const probHtml = Object.entries(data.probabilities).map(([cls, p]) => `
                    <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
                        <div style="width:80px; font-size:0.82rem; color:#374151; flex-shrink:0;">${cls}</div>
                        <div style="flex:1; background:#E5E7EB; border-radius:4px; height:8px; overflow:hidden;">
                            <div style="width:${(p*100).toFixed(1)}%; background:${p === data.confidence ? '#6366F1' : '#A5B4FC'}; height:100%;"></div>
                        </div>
                        <div style="width:42px; text-align:right; font-size:0.82rem; color:#6B7280;">${(p*100).toFixed(1)}%</div>
                    </div>`).join('');
                document.getElementById('predict-probabilities').innerHTML = probHtml;
                document.getElementById('predict-result').style.display = 'block';
            } catch (e) {
                // ── 6. 推理失败时显示错误信息（如特征数量不匹配、部署未运行等）
                document.getElementById('predict-error').textContent = e.message;
                document.getElementById('predict-error').style.display = 'block';
            }
        }

        async function confirmDeploy() {
            const deploymentName = document.getElementById('deploy-name').value.trim();
            if (!deploymentName) {
                showNotification('请输入服务名称', 'error');
                return;
            }
            const replicas = parseInt(document.getElementById('deploy-replicas').value);
            const port = Math.floor(Math.random() * 1000) + 9001;
            // 保存modelId再关闭弹窗，避免closeDeployModal()将其置null
            const deployModelId = pendingDeployModelId;
            closeDeployModal();

            try {
                await apiRequest(`/api/models/${deployModelId}/deploy`, {
                    method: 'POST',
                    body: JSON.stringify({
                        name: deploymentName,
                        model_id: deployModelId,
                        replicas: replicas,
                        port: port
                    })
                });

                showNotification('部署任务已提交，正在部署中...', 'success');
                showSection('deployment');
                await loadDeployments();
                startDeploymentPolling();
            } catch (error) {
                showNotification('部署失败: ' + error.message, 'error');
            }
        }

        function startDeploymentPolling() {
            if (deploymentPollingTimer) clearInterval(deploymentPollingTimer);
            deploymentPollingTimer = setInterval(async () => {
                const section = document.getElementById('deployment-section');
                if (!section || section.classList.contains('d-none')) {
                    clearInterval(deploymentPollingTimer);
                    deploymentPollingTimer = null;
                    return;
                }
                const deployments = await apiRequest('/api/deployments').catch(() => []);
                const hasPending = deployments.some(d => d.status === 'pending');
                await loadDeployments();
                if (!hasPending) {
                    clearInterval(deploymentPollingTimer);
                    deploymentPollingTimer = null;
                }
            }, 3000);
        }

        function startTrainingPolling() {
            if (trainingPollingTimer) clearInterval(trainingPollingTimer);
            trainingPollingTimer = setInterval(async () => {
                const section = document.getElementById('training-section');
                if (!section || section.classList.contains('d-none')) {
                    clearInterval(trainingPollingTimer);
                    trainingPollingTimer = null;
                    return;
                }
                const tasks = await apiRequest('/api/tasks').catch(() => []);
                const hasRunning = tasks.some(t => t.status === 'pending' || t.status === 'running');
                await loadTasks();
                if (!hasRunning) {
                    clearInterval(trainingPollingTimer);
                    trainingPollingTimer = null;
                }
            }, 3000);
        }

        // ======================
        // 确认对话框（替换 confirm()）
        // ======================
        let _confirmCallback = null;
        function showConfirm(title, msg, onOk, danger = true) {
            document.getElementById('confirm-title').textContent = title;
            document.getElementById('confirm-msg').textContent = msg;
            const btn = document.getElementById('confirm-ok-btn');
            btn.style.background = danger ? '#EF4444' : '#6366F1';
            btn.textContent = danger ? '确认删除' : '确认';
            _confirmCallback = onOk;
            document.getElementById('confirm-modal').style.display = 'flex';
        }
        function closeConfirm() {
            document.getElementById('confirm-modal').style.display = 'none';
            _confirmCallback = null;
        }
        function confirmOk() {
            document.getElementById('confirm-modal').style.display = 'none';
            if (_confirmCallback) _confirmCallback();
            _confirmCallback = null;
        }

        // ======================
        // 训练任务管理
        // ======================
        function calcElapsed(startedAt, completedAt) {
            if (!startedAt) return '-';
            const start = new Date(startedAt);
            const end = completedAt ? new Date(completedAt) : new Date();
            const secs = Math.floor((end - start) / 1000);
            if (secs < 60) return secs + 's';
            if (secs < 3600) return Math.floor(secs/60) + 'm ' + (secs%60) + 's';
            return Math.floor(secs/3600) + 'h ' + Math.floor((secs%3600)/60) + 'm';
        }

        // 全局数据缓存 + 分页状态
        let allTasksData = [];
        let allDeploymentsData = [];
        const PAGE_SIZE = 10;
        let taskPage = 1;
        let deployPage = 1;

        function animateStatNums(el) {
            el.querySelectorAll('.stat-num').forEach(n => {
                n.style.animation = 'none';
                n.offsetHeight; // reflow
                n.style.animation = '';
            });
        }

        function renderTaskRows(tasks) {
            const container = document.getElementById('tasks-container');
            const total = tasks.length;
            const start = (taskPage - 1) * PAGE_SIZE;
            const paged = tasks.slice(start, start + PAGE_SIZE);

            if (total === 0) {
                container.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:48px 0;">
                    <i class="fas fa-inbox" style="font-size:2.5rem; color:#D1D5DB; display:block; margin-bottom:12px;"></i>
                    <div style="color:#9CA3AF; font-size:0.9rem;">没有符合条件的训练任务</div>
                </td></tr>`;
                renderPagination('task-pagination', total, taskPage, p => { taskPage = p; renderTaskRows(tasks); });
                return;
            }

            const statusCfg = {
                pending:   {color:'#F59E0B', bg:'#FFFBEB', label:'排队中',  icon:'fas fa-clock'},
                running:   {color:'#6366F1', bg:'#EEF2FF', label:'训练中',  icon:'fas fa-spinner fa-spin'},
                completed: {color:'#10B981', bg:'#ECFDF5', label:'已完成',  icon:'fas fa-check-circle'},
                failed:    {color:'#EF4444', bg:'#FEF2F2', label:'失败',    icon:'fas fa-times-circle'},
                stopped:   {color:'#9CA3AF', bg:'#F9FAFB', label:'已停止',  icon:'fas fa-stop-circle'},
            };

            container.innerHTML = paged.map(task => {
                const sc = statusCfg[task.status] || statusCfg.stopped;
                const pct = (task.progress || 0).toFixed(1);
                const barColor = task.status === 'failed' ? '#EF4444' : task.status === 'completed' ? '#10B981' : '#6366F1';
                const elapsed = calcElapsed(task.started_at, task.completed_at);
                const shortId = task.task_id ? task.task_id.slice(-8) : '-';
                return `<tr>
                    <td class="hide-mobile"><span title="${task.task_id}" style="font-family:monospace; font-size:0.8rem; background:#F3F4F6; padding:2px 6px; border-radius:4px;">${shortId}</span></td>
                    <td style="font-weight:500; max-width:150px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${task.name}">${task.name}</td>
                    <td class="hide-mobile" style="font-size:0.85rem; color:#6B7280;">${task.model_name || '—'}</td>
                    <td><span style="display:inline-flex; align-items:center; gap:5px; padding:4px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; background:${sc.bg}; color:${sc.color};"><i class="${sc.icon}"></i>${sc.label}</span></td>
                    <td style="min-width:160px;">
                        <div style="display:flex; align-items:center; gap:8px;">
                            <div style="flex:1; background:#E5E7EB; border-radius:999px; height:7px; overflow:hidden;">
                                <div style="width:${pct}%; height:100%; background:${barColor}; border-radius:999px; transition:width 0.4s;"></div>
                            </div>
                            <span style="font-size:0.75rem; color:#6B7280; white-space:nowrap; min-width:65px;">${pct}% (${task.current_epoch}/${task.total_epochs})</span>
                        </div>
                    </td>
                    <td class="hide-mobile" style="font-size:0.85rem; color:#6B7280;">${elapsed}</td>
                    <td class="hide-mobile" style="font-size:0.82rem; color:#9CA3AF;">${formatDate(task.created_at)}</td>
                    <td style="white-space:nowrap; display:flex; gap:6px; align-items:center;">
                        ${task.status === 'running' || task.status === 'pending' ? `<button class="btn-sm btn-outline-sm" onclick="stopTask('${task.task_id}')"><i class="fas fa-stop"></i> 停止</button>` : ''}
                        ${task.status === 'completed' ? `<button class="btn-sm btn-primary-sm" onclick="showTaskDetail('${task.task_id}')"><i class="fas fa-chart-bar"></i> 结果</button>` : ''}
                        ${task.status !== 'running' && task.status !== 'pending' ? `<button class="btn-sm btn-outline-sm" style="color:#EF4444; border-color:#FCA5A5;" onclick="deleteTask('${task.task_id}')"><i class="fas fa-trash"></i></button>` : `<button class="btn-sm btn-outline-sm" style="color:#EF4444; border-color:#FCA5A5;" onclick="stopThenDeleteTask('${task.task_id}')"><i class="fas fa-trash"></i></button>`}
                    </td>
                </tr>`;
            }).join('');
            renderPagination('task-pagination', total, taskPage, p => { taskPage = p; renderTaskRows(tasks); });
        }

        function filterTasks() {
            taskPage = 1;
            const q = (document.getElementById('task-search')?.value || '').toLowerCase();
            const s = document.getElementById('task-status-filter')?.value || '';
            const filtered = allTasksData.filter(t =>
                (!q || t.name.toLowerCase().includes(q) || (t.model_name||'').toLowerCase().includes(q)) &&
                (!s || t.status === s)
            );
            renderTaskRows(filtered);
        }

        function renderDeployRows(deployments) {
            const container = document.getElementById('deployments-container');
            const total = deployments.length;
            const start = (deployPage - 1) * PAGE_SIZE;
            const paged = deployments.slice(start, start + PAGE_SIZE);

            if (total === 0) {
                container.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:48px 0;">
                    <i class="fas fa-rocket" style="font-size:2.5rem; color:#D1D5DB; display:block; margin-bottom:12px;"></i>
                    <div style="color:#9CA3AF; font-size:0.9rem;">没有符合条件的部署服务</div>
                </td></tr>`;
                renderPagination('deploy-pagination', total, deployPage, p => { deployPage = p; renderDeployRows(deployments); });
                return;
            }

            const statusCfg = {
                pending: {color:'#F59E0B', bg:'#FFFBEB', label:'部署中', icon:'fas fa-spinner fa-spin'},
                running: {color:'#10B981', bg:'#ECFDF5', label:'运行中', icon:'fas fa-circle'},
                stopped: {color:'#9CA3AF', bg:'#F9FAFB', label:'已停止', icon:'fas fa-stop-circle'},
                failed:  {color:'#EF4444', bg:'#FEF2F2', label:'失败',   icon:'fas fa-times-circle'},
            };

            container.innerHTML = paged.map(d => {
                const healthColor = d.health_status === 'healthy' ? '#10B981' : d.health_status === 'unhealthy' ? '#EF4444' : '#9CA3AF';
                const healthLabel = d.health_status === 'healthy' ? '健康' : d.health_status === 'unhealthy' ? '异常' : '未知';
                const sc = statusCfg[d.status] || statusCfg.stopped;
                let endpointHtml = '<span style="color:#D1D5DB;">—</span>';
                if (d.endpoint && d.status === 'running') {
                    endpointHtml = `<div style="display:flex; align-items:center; gap:6px; max-width:180px;">
                        <a href="${d.endpoint}" target="_blank" style="color:#6366F1; text-decoration:none; font-size:0.78rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:130px;" title="${d.endpoint}">${d.endpoint}</a>
                        <button onclick="copyEndpoint('${d.endpoint}')" title="复制端点" style="border:none; background:none; cursor:pointer; color:#9CA3AF; font-size:0.85rem; padding:0; flex-shrink:0;"><i class="fas fa-copy"></i></button>
                    </div>`;
                }
                const deployTime = d.deployed_at ? formatDate(d.deployed_at) : (d.created_at ? formatDate(d.created_at) : '—');
                const shortId = d.deployment_id ? d.deployment_id.slice(-8) : '-';
                return `<tr>
                    <td class="hide-mobile"><span title="${d.deployment_id}" style="font-family:monospace; font-size:0.8rem; background:#F3F4F6; padding:2px 6px; border-radius:4px;">${shortId}</span></td>
                    <td style="font-weight:500;">${d.name}</td>
                    <td class="hide-mobile" style="font-size:0.85rem; color:#6B7280;">${d.model_name || '—'}</td>
                    <td><span style="display:inline-flex; align-items:center; gap:5px; padding:4px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; background:${sc.bg}; color:${sc.color};"><i class="${sc.icon}"></i>${sc.label}</span></td>
                    <td class="hide-mobile"><span style="color:${healthColor}; font-weight:600; display:inline-flex; align-items:center; gap:4px; padding:4px 10px; background:${healthColor}15; border-radius:20px; font-size:0.78rem;">● ${healthLabel}</span></td>
                    <td><div style="display:flex; align-items:center; gap:6px;"><span style="font-weight:600; color:#374151;">${d.replicas}</span>${d.status === 'running' ? `<button onclick="openScaleModal('${d.deployment_id}', ${d.replicas})" title="调整实例数" style="border:none; background:none; cursor:pointer; color:#6366F1; font-size:0.78rem; padding:0;"><i class="fas fa-arrows-alt-v"></i></button>` : ''}</div></td>
                    <td class="hide-mobile"><span style="font-size:0.82rem; color:${(d.request_count||0)>0?'#6366F1':'#9CA3AF'}; font-weight:${(d.request_count||0)>0?'600':'400'};">${d.request_count||0} 次</span></td>
                    <td class="hide-mobile">${endpointHtml}</td>
                    <td class="hide-mobile" style="font-size:0.82rem; color:#9CA3AF; white-space:nowrap;">${deployTime}</td>
                    <td style="white-space:nowrap; display:flex; gap:6px; align-items:center;">
                        ${d.status === 'running' ? `<button class="btn-sm btn-primary-sm" onclick="openPredictModal('${d.deployment_id}', '${d.name.replace(/'/g, "\\'")}')"><i class="fas fa-flask"></i> 推理</button>` : ''}
                        ${d.status === 'running' ? `<button class="btn-sm btn-outline-sm" onclick="stopDeployment('${d.deployment_id}')"><i class="fas fa-stop"></i> 停止</button>` : ''}
                        ${d.status === 'pending' ? `<button class="btn-sm btn-outline-sm" style="color:#F59E0B; border-color:#FCD34D;" onclick="stopDeployment('${d.deployment_id}')"><i class="fas fa-ban"></i> 取消</button>` : ''}
                        ${(d.status === 'stopped' || d.status === 'failed') ? `<button class="btn-sm btn-primary-sm" onclick="deployModelById(${d.model_id}, '${d.name.replace(/'/g, "\\'")}')" title="重新部署该模型"><i class="fas fa-redo"></i> 重新部署</button>` : ''}
                        ${d.status !== 'running' ? `<button class="btn-sm btn-outline-sm" style="color:#EF4444; border-color:#FCA5A5;" onclick="deleteDeployment('${d.deployment_id}')"><i class="fas fa-trash"></i></button>` : `<button class="btn-sm btn-outline-sm" style="color:#EF4444; border-color:#FCA5A5;" onclick="stopThenDelete('${d.deployment_id}')"><i class="fas fa-trash"></i></button>`}
                    </td>
                </tr>`;
            }).join('');
            renderPagination('deploy-pagination', total, deployPage, p => { deployPage = p; renderDeployRows(deployments); });
        }

        function filterDeployments() {
            deployPage = 1;
            const q = (document.getElementById('deploy-search')?.value || '').toLowerCase();
            const s = document.getElementById('deploy-status-filter')?.value || '';
            const filtered = allDeploymentsData.filter(d =>
                (!q || d.name.toLowerCase().includes(q) || (d.model_name||'').toLowerCase().includes(q)) &&
                (!s || d.status === s)
            );
            renderDeployRows(filtered);
        }

        function renderPagination(containerId, total, currentPage, onPageChange) {
            let el = document.getElementById(containerId);
            if (!el) return;
            const totalPages = Math.ceil(total / PAGE_SIZE);
            if (totalPages <= 1) { el.innerHTML = ''; return; }
            const pages = [];
            for (let i = 1; i <= totalPages; i++) pages.push(i);
            el.innerHTML = `<div style="display:flex; gap:6px; justify-content:flex-end; padding:12px 16px; align-items:center; font-size:0.85rem; color:#6B7280;">
                <span>共 ${total} 条</span>
                ${pages.map(p => `<button onclick="(${onPageChange.toString()})(${p})" style="padding:4px 10px; border-radius:6px; border:1px solid ${p===currentPage?'#6366F1':'#D1D5DB'}; background:${p===currentPage?'#6366F1':'#fff'}; color:${p===currentPage?'#fff':'#374151'}; cursor:pointer; font-size:0.82rem;">${p}</button>`).join('')}
            </div>`;
        }

        async function loadTasks() {
            try {
                const tasks = await apiRequest('/api/tasks');
                allTasksData = tasks;
                taskPage = 1;

                // 统计卡片
                const total = tasks.length;
                const running = tasks.filter(t => t.status === 'running').length;
                const pending = tasks.filter(t => t.status === 'pending').length;
                const completed = tasks.filter(t => t.status === 'completed').length;
                const failed = tasks.filter(t => t.status === 'failed').length;
                const statsEl = document.getElementById('train-stats');
                if (statsEl) {
                    statsEl.innerHTML = [
                        {label:'总任务', val:total, color:'#6366F1', icon:'fa-tasks'},
                        {label:'运行中', val:running + pending, color:'#10B981', icon:'fa-spinner'},
                        {label:'已完成', val:completed, color:'#3B82F6', icon:'fa-check-circle'},
                        {label:'失败', val:failed, color:'#EF4444', icon:'fa-times-circle'},
                    ].map(s => `
                        <div style="background:#fff; border-radius:12px; padding:16px 20px; box-shadow:0 1px 3px rgba(0,0,0,0.08); display:flex; align-items:center; gap:14px;">
                            <div style="width:42px; height:42px; border-radius:10px; background:${s.color}18; display:flex; align-items:center; justify-content:center; color:${s.color}; font-size:1.1rem; flex-shrink:0;"><i class="fas ${s.icon}"></i></div>
                            <div><div class="stat-num" style="font-size:1.5rem; font-weight:700; color:#111827;">${s.val}</div><div style="font-size:0.78rem; color:#6B7280;">${s.label}</div></div>
                        </div>`).join('');
                    animateStatNums(statsEl);
                }

                filterTasks();
            } catch (error) {
                showNotification('加载任务失败: ' + error.message, 'error');
            }
        }

        async function showTaskDetail(taskId) {
            try {
                const task = await apiRequest('/api/tasks/' + taskId);
                const el = document.getElementById('task-detail-content');
                const totalEpochs = task.total_epochs || 10;

                // 优先使用后端存储的真实指标，否则降级为插值演示数据
                let epochs;
                const realMetrics = task.config && task.config._metrics;
                if (realMetrics && realMetrics.length > 0) {
                    epochs = realMetrics.map(m => ({
                        epoch: m.epoch,
                        acc: parseFloat(m.acc).toFixed(4),
                        loss: parseFloat(m.loss).toFixed(4)
                    }));
                } else {
                    // 降级：对未经真实训练的旧任务做插值演示
                    const finalAcc = 0.78 + Math.random() * 0.18;
                    epochs = Array.from({length: totalEpochs}, (_, i) => {
                        const ratio = (i + 1) / totalEpochs;
                        const acc = (finalAcc * (0.3 + 0.7 * Math.pow(ratio, 0.5))).toFixed(4);
                        const loss = (0.8 * Math.pow(1 - ratio * 0.85, 1.5) + 0.01 + Math.random() * 0.02).toFixed(4);
                        return {epoch: i+1, acc, loss};
                    });
                }
                const elapsed = calcElapsed(task.started_at, task.completed_at);
                el.innerHTML = `
                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:20px;">
                        ${[
                            ['任务ID', task.task_id],
                            ['任务名称', task.name],
                            ['所属模型', task.model_name || '—'],
                            ['训练轮数', task.total_epochs + ' epochs'],
                            ['耗时', elapsed],
                            ['完成时间', task.completed_at ? formatDate(task.completed_at) : '—'],
                        ].map(([k,v]) => `<div style="background:#F9FAFB; border-radius:8px; padding:10px 14px;">
                            <div style="font-size:0.72rem; color:#9CA3AF; margin-bottom:3px;">${k}</div>
                            <div style="font-size:0.9rem; font-weight:600; color:#111827;">${v}</div>
                        </div>`).join('')}
                    </div>
                    <div style="font-weight:600; font-size:0.875rem; margin-bottom:10px; color:#374151;">
                        训练过程曲线
                        ${realMetrics && realMetrics.length > 0
                            ? '<span style="font-size:0.75rem; color:#10B981; font-weight:400; margin-left:8px;">● 真实训练数据</span>'
                            : '<span style="font-size:0.75rem; color:#F59E0B; font-weight:400; margin-left:8px;">● 演示数据</span>'}
                    </div>
                    <canvas id="task-chart" height="160" style="width:100%;"></canvas>
                    <div style="margin-top:16px; max-height:180px; overflow-y:auto; border:1px solid #E5E7EB; border-radius:8px;">
                        <table style="width:100%; font-size:0.78rem; border-collapse:collapse;">
                            <thead><tr style="background:#F9FAFB; border-bottom:1px solid #E5E7EB;">
                                <th style="padding:7px 12px; text-align:left; color:#6B7280;">Epoch</th>
                                <th style="padding:7px 12px; text-align:left; color:#6B7280;">准确率</th>
                                <th style="padding:7px 12px; text-align:left; color:#6B7280;">Loss</th>
                            </tr></thead>
                            <tbody>${epochs.map(e => `<tr style="border-bottom:1px solid #F3F4F6;">
                                <td style="padding:6px 12px;">${e.epoch}</td>
                                <td style="padding:6px 12px; color:#10B981; font-weight:600;">${(parseFloat(e.acc)*100).toFixed(2)}%</td>
                                <td style="padding:6px 12px; color:#EF4444;">${e.loss}</td>
                            </tr>`).join('')}</tbody>
                        </table>
                    </div>
                    ${(() => {
                        const cm = task.config && task.config._confusion_matrix;
                        if (!cm) return '';
                        const mat = cm.matrix, cls = cm.classes;
                        const maxVal = Math.max(...mat.flat());
                        const rows = mat.map((row, i) =>
                            `<tr><td style="padding:4px 8px; font-size:0.78rem; color:#6B7280; white-space:nowrap;">${cls[i]}</td>` +
                            row.map((v, j) => {
                                const intensity = maxVal > 0 ? v / maxVal : 0;
                                const bg = i === j
                                    ? `rgba(99,102,241,${0.15 + intensity * 0.7})`
                                    : `rgba(239,68,68,${intensity * 0.5})`;
                                return `<td style="padding:6px 10px; text-align:center; background:${bg}; font-weight:${i===j?'700':'400'}; font-size:0.82rem;">${v}</td>`;
                            }).join('') + '</tr>'
                        ).join('');
                        const headers = cls.map(c => `<th style="padding:4px 10px; font-size:0.75rem; color:#6B7280;">${c}</th>`).join('');
                        return `<div style="margin-top:16px;">
                            <div style="font-weight:600; font-size:0.875rem; margin-bottom:8px; color:#374151;">混淆矩阵</div>
                            <div style="overflow-x:auto;">
                            <table style="border-collapse:collapse; font-size:0.82rem;">
                                <thead><tr><th></th>${headers}</tr></thead>
                                <tbody>${rows}</tbody>
                            </table></div>
                            <div style="font-size:0.72rem; color:#9CA3AF; margin-top:4px;">行=真实标签，列=预测标签，对角线为正确预测</div>
                        </div>`;
                    })()}
                    ${(() => {
                        const fi = task.config && task.config._feature_importance;
                        if (!fi || !fi.features || fi.features.length === 0) return '';
                        const maxScore = Math.max(...fi.scores);
                        const methodLabel = fi.method === 'permutation'
                            ? '排列重要性（Permutation Importance）'
                            : '基尼重要性（Gini Importance）';
                        const bars = fi.features.map((name, i) => {
                            const pct = maxScore > 0 ? (fi.scores[i] / maxScore * 100).toFixed(1) : 0;
                            const scoreStr = (fi.scores[i] * 100).toFixed(2) + '%';
                            return `<div style="display:flex;align-items:center;margin-bottom:6px;gap:8px;">
                                <div style="width:130px;font-size:0.75rem;color:#374151;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${name}">${name}</div>
                                <div style="flex:1;background:#F3F4F6;border-radius:4px;height:16px;overflow:hidden;">
                                    <div style="width:${pct}%;height:100%;background:linear-gradient(90deg,#6366F1,#8B5CF6);border-radius:4px;"></div>
                                </div>
                                <div style="width:44px;font-size:0.75rem;color:#6B7280;text-align:right;">${scoreStr}</div>
                            </div>`;
                        }).join('');
                        return `<div style="margin-top:16px;">
                            <div style="font-weight:600;font-size:0.875rem;margin-bottom:4px;color:#374151;">特征重要性分析</div>
                            <div style="font-size:0.72rem;color:#9CA3AF;margin-bottom:10px;">方法：${methodLabel} &nbsp;|&nbsp; 值越大表示对模型预测贡献越高</div>
                            ${bars}
                        </div>`;
                    })()}`;
                document.getElementById('task-detail-modal').style.display = 'flex';
                // 绘制 canvas 图表
                setTimeout(() => {
                    const canvas = document.getElementById('task-chart');
                    if (!canvas) return;
                    const ctx = canvas.getContext('2d');
                    const W = canvas.offsetWidth || 480; canvas.width = W;
                    const H = 160; ctx.clearRect(0,0,W,H);
                    const pad = {l:36,r:10,t:10,b:24};
                    const pw = W-pad.l-pad.r, ph = H-pad.t-pad.b;
                    ctx.strokeStyle='#F3F4F6'; ctx.lineWidth=1;
                    [0,0.25,0.5,0.75,1].forEach((v,i)=>{
                        const y=pad.t+ph*i/4;
                        ctx.beginPath(); ctx.moveTo(pad.l,y); ctx.lineTo(pad.l+pw,y); ctx.stroke();
                        ctx.fillStyle='#9CA3AF'; ctx.font='10px sans-serif'; ctx.textAlign='right';
                        ctx.fillText((100-i*25)+'%',pad.l-4,y+3);
                    });
                    const drawL = (arr,color,max=1)=>{
                        if(arr.length<2) return;
                        ctx.beginPath(); ctx.strokeStyle=color; ctx.lineWidth=2;
                        arr.forEach((v,i)=>{
                            const x=pad.l+(i/(arr.length-1))*pw;
                            const y=pad.t+ph-(v/max)*ph;
                            i===0?ctx.moveTo(x,y):ctx.lineTo(x,y);
                        }); ctx.stroke();
                    };
                    drawL(epochs.map(e=>parseFloat(e.acc)),'#6366F1');
                    drawL(epochs.map(e=>parseFloat(e.loss)),'#EF4444', Math.max(...epochs.map(e=>parseFloat(e.loss))));
                    ctx.fillStyle='#6366F1'; ctx.fillText('━ 准确率', pad.l+50, H-5);
                    ctx.fillStyle='#EF4444'; ctx.fillText('━ Loss', pad.l+120, H-5);
                }, 50);
            } catch(e) {
                showNotification('加载详情失败', 'error');
            }
        }

        async function stopTask(taskId) {
            showConfirm('停止训练', '确定要停止该训练任务吗？已完成的轮次不会丢失。', async () => {
                try {
                    await apiRequest(`/api/tasks/${taskId}/stop`, {method:'POST'});
                    showNotification('训练任务已停止', 'success');
                    await loadTasks();
                } catch (error) {
                    showNotification('停止失败: ' + error.message, 'error');
                }
            }, false);
        }

        async function deleteTask(taskId) {
            showConfirm('删除任务', '确定要删除这个训练任务记录吗？', async () => {
                try {
                    await apiRequest(`/api/tasks/${taskId}`, {method:'DELETE'});
                    showNotification('训练任务已删除', 'success');
                    await loadTasks();
                    await refreshDashboard();
                } catch (error) {
                    showNotification('删除失败: ' + error.message, 'error');
                }
            });
        }

        async function stopThenDeleteTask(taskId) {
            showConfirm('停止并删除', '将先停止训练任务，再删除记录，确定吗？', async () => {
                try {
                    await apiRequest(`/api/tasks/${taskId}/stop`, {method:'POST'});
                    await apiRequest(`/api/tasks/${taskId}`, {method:'DELETE'});
                    showNotification('训练任务已停止并删除', 'success');
                    await loadTasks();
                    await refreshDashboard();
                } catch (error) {
                    showNotification('操作失败: ' + error.message, 'error');
                }
            });
        }

        // ======================
        // 部署管理
        // ======================
        let scaleDeploymentId = null;
        let scaleCurrentReplicas = 1;

        function openScaleModal(deploymentId, currentReplicas) {
            scaleDeploymentId = deploymentId;
            scaleCurrentReplicas = currentReplicas;
            document.getElementById('scale-count').textContent = currentReplicas;
            document.getElementById('scale-modal').style.display = 'flex';
        }
        function closeScaleModal() {
            document.getElementById('scale-modal').style.display = 'none';
            scaleDeploymentId = null;
        }
        function scaleAdjust(delta) {
            const el = document.getElementById('scale-count');
            let val = parseInt(el.textContent) + delta;
            val = Math.max(1, Math.min(10, val));
            el.textContent = val;
        }
        async function submitScale() {
            const replicas = parseInt(document.getElementById('scale-count').textContent);
            const id = scaleDeploymentId;
            closeScaleModal();
            try {
                await apiRequest(`/api/deployments/${id}/scale`, {
                    method: 'POST',
                    body: JSON.stringify({replicas})
                });
                showNotification(`实例数已调整为 ${replicas}`, 'success');
                await loadDeployments();
            } catch(e) {
                showNotification('调整失败: ' + e.message, 'error');
            }
        }

        function copyEndpoint(url) {
            navigator.clipboard.writeText(url).then(
                () => showNotification('端点已复制到剪贴板', 'success'),
                () => showNotification('复制失败，请手动复制', 'warning')
            );
        }

        async function loadDeployments() {
            try {
                const deployments = await apiRequest('/api/deployments');
                allDeploymentsData = deployments;
                deployPage = 1;

                // 统计卡片
                const running  = deployments.filter(d => d.status === 'running').length;
                const pending  = deployments.filter(d => d.status === 'pending').length;
                const stopped  = deployments.filter(d => d.status === 'stopped' || d.status === 'failed').length;
                const healthy  = deployments.filter(d => d.health_status === 'healthy').length;
                const healthPct = running > 0 ? Math.round(healthy / running * 100) : 0;
                const statsEl = document.getElementById('deploy-stats');
                if (statsEl) {
                    statsEl.innerHTML = [
                        {label:'运行中', val:running,     color:'#10B981', icon:'fa-play-circle'},
                        {label:'部署中', val:pending,     color:'#F59E0B', icon:'fa-spinner'},
                        {label:'已停止', val:stopped,     color:'#9CA3AF', icon:'fa-stop-circle'},
                        {label:'健康率', val:healthPct+'%', color:'#6366F1', icon:'fa-heartbeat'},
                    ].map(s => `
                        <div style="background:#fff; border-radius:12px; padding:16px 20px; box-shadow:0 1px 3px rgba(0,0,0,0.08); display:flex; align-items:center; gap:14px;">
                            <div style="width:42px; height:42px; border-radius:10px; background:${s.color}18; display:flex; align-items:center; justify-content:center; color:${s.color}; font-size:1.1rem; flex-shrink:0;"><i class="fas ${s.icon}"></i></div>
                            <div><div class="stat-num" style="font-size:1.5rem; font-weight:700; color:#111827;">${s.val}</div><div style="font-size:0.78rem; color:#6B7280;">${s.label}</div></div>
                        </div>`).join('');
                    animateStatNums(statsEl);
                }

                filterDeployments();
            } catch (error) {
                showNotification('加载部署失败: ' + error.message, 'error');
            }
        }

        async function stopDeployment(deploymentId) {
            const isCancel = allDeploymentsData.find(d => d.deployment_id === deploymentId)?.status === 'pending';
            const title = isCancel ? '取消部署' : '停止部署';
            const msg   = isCancel ? '确定取消正在部署中的任务吗？' : '停止后服务将无法访问，确定吗？';
            showConfirm(title, msg, async () => {
                try {
                    await apiRequest(`/api/deployments/${deploymentId}/stop`, {method:'POST'});
                    showNotification(isCancel ? '部署已取消' : '部署已停止', 'success');
                    // 同步刷新部署列表和模型列表，让模型状态立即更新
                    await Promise.all([loadDeployments(), loadModels(), refreshDashboard()]);
                } catch (error) {
                    showNotification('操作失败: ' + error.message, 'error');
                }
            }, false);
        }

        async function deleteDeployment(deploymentId) {
            showConfirm('删除部署', '确定要删除这个部署记录吗？此操作不可恢复。', async () => {
                try {
                    await apiRequest(`/api/deployments/${deploymentId}`, {method:'DELETE'});
                    showNotification('部署已删除', 'success');
                    await Promise.all([loadDeployments(), loadModels(), refreshDashboard()]);
                } catch (error) {
                    showNotification('删除失败: ' + error.message, 'error');
                }
            });
        }

        async function stopThenDelete(deploymentId) {
            showConfirm('停止并删除', '将先停止运行中的部署并删除记录，确定吗？', async () => {
                try {
                    showNotification('正在停止部署...', 'info');
                    await apiRequest(`/api/deployments/${deploymentId}/stop`, {method:'POST'});
                    await apiRequest(`/api/deployments/${deploymentId}`, {method:'DELETE'});
                    showNotification('部署已停止并删除', 'success');
                    await Promise.all([loadDeployments(), loadModels(), refreshDashboard()]);
                } catch (error) {
                    showNotification('操作失败: ' + error.message, 'error');
                    await loadDeployments(); // 失败时也刷新，显示真实状态
                }
            });
        }

        // ======================
        // 演示数据
        // ======================
        async function loadDemoData() {
            try {
                await apiRequest('/api/demo/create-sample-data', {
                    method: 'POST'
                });

                showNotification('演示数据创建成功！', 'success');
                await refreshDashboard();
                await loadModels();
                await loadTasks();
                await loadDeployments();
            } catch (error) {
                showNotification('创建演示数据失败: ' + error.message, 'error');
            }
        }

        // ======================
        // 工具函数
        // ======================
        function getStatusText(status) {
            const statusMap = {
                'draft': '草稿',
                'training': '训练中',
                'trained': '已训练',
                'deployed': '已部署',
                'failed': '失败',
                'pending': '等待中',
                'running': '运行中',
                'completed': '已完成',
                'stopped': '已停止'
            };
            return statusMap[status] || status;
        }

        function formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });
        }



        function showSection(sectionId) {
            // 切换页面时停止相关轮询
            if (sectionId !== 'training' && trainingPollingTimer) {
                clearInterval(trainingPollingTimer);
                trainingPollingTimer = null;
            }
            if (sectionId !== 'deployment' && deploymentPollingTimer) {
                clearInterval(deploymentPollingTimer);
                deploymentPollingTimer = null;
            }
            if (sectionId !== 'monitoring' && monitoringPollingTimer) {
                clearInterval(monitoringPollingTimer);
                monitoringPollingTimer = null;
            }

            // 隐藏所有 section（同时清除内联样式避免冲突）
            document.querySelectorAll('main section').forEach(section => {
                section.classList.add('d-none');
                section.style.display = '';
            });

            // 显示目标部分
            const target = document.getElementById(`${sectionId}-section`);
            if (target) {
                target.classList.remove('d-none');
                target.style.display = '';
            }

            // 更新侧边栏激活状态
            document.querySelectorAll('.nav-item').forEach(item => {
                item.classList.remove('active');
            });

            // 为对应的侧边栏项添加active类
            const navItem = Array.from(document.querySelectorAll('.nav-item')).find(item =>
                item.querySelector('.nav-text') && item.querySelector('.nav-text').textContent.includes(getSectionTitle(sectionId))
            );
            if (navItem) {
                navItem.classList.add('active');
            }

            // 根据section加载对应数据
            if (sectionId === 'models') {
                loadModels();
            } else if (sectionId === 'training') {
                loadTasks().then(() => startTrainingPolling());
            } else if (sectionId === 'deployment') {
                loadDeployments().then(() => startDeploymentPolling());
            } else if (sectionId === 'dashboard') {
                refreshDashboard();
            } else if (sectionId === 'workflow') {
                loadWorkflowList();
            } else if (sectionId === 'monitoring') {
                loadMonitoring();
                startMonitoringPolling();
            } else {
                initModuleSection(sectionId);
            }
        }
        
        function getSectionTitle(sectionId) {
            const titles = {
                'dashboard': '系统仪表板',
                'models': 'AI模型管理',
                'training': '训练任务',
                'deployment': '部署管理',
                'workflow': '工作流设计',
                'monitoring': '系统监控'
            };
            return titles[sectionId] || '';
        }
        
        function showNotification(message, type = 'success') {
            const colors = { error: '#EF4444', success: '#10B981', info: '#6366F1', warning: '#F59E0B' };
            const icons  = { error: 'fas fa-exclamation-circle', success: 'fas fa-check-circle', info: 'fas fa-info-circle', warning: 'fas fa-exclamation-triangle' };
            // 创建一个临时的通知元素
            const notification = document.createElement('div');
            // 计算已有通知数，向下偏移避免叠加
            const existing = document.querySelectorAll('.app-notification').length;
            notification.className = 'app-notification';
            notification.style.cssText = `
                position: fixed;
                top: ${20 + existing * 68}px;
                right: 20px;
                background: ${colors[type] || colors.success};
                color: white;
                padding: 14px 20px;
                border-radius: 12px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.15);
                z-index: 1000;
                animation: slideIn 0.3s ease;
                display: flex;
                align-items: center;
                gap: 12px;
                font-weight: 500;
            `;
            
            const icon = icons[type] || icons.success;
            notification.innerHTML = `
                <i class="${icon}"></i>
                <span>${message}</span>
            `;

            document.body.appendChild(notification);

            // 3秒后移除通知
            setTimeout(() => {
                notification.style.animation = 'slideOut 0.3s ease';
                setTimeout(() => {
                    if (notification.parentNode) notification.parentNode.removeChild(notification);
                }, 300);
            }, 3000);
        }
        
        // 为CSS添加动画
        const style = document.createElement('style');
        style.textContent = `
            @keyframes slideIn {
                from { transform: translateX(100%); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }
            @keyframes slideOut {
                from { transform: translateX(0); opacity: 1; }
                to { transform: translateX(100%); opacity: 0; }
            }
            @keyframes wf-pulse {
                0%, 100% { box-shadow: 0 0 0 4px rgba(99,102,241,0.35); }
                50% { box-shadow: 0 0 0 8px rgba(99,102,241,0.15); }
            }
            .wf-port-btn:hover {
                transform: translateY(-50%) scale(1.4) !important;
                opacity: 1 !important;
            }
            .badge {
                padding: 4px 12px;
                border-radius: 9999px;
                font-size: 12px;
                font-weight: 600;
                color: white;
            }
            .grid { display: grid; }
            .grid-cols-4 { grid-template-columns: repeat(4, 1fr); }
            .opacity-50 { opacity: 0.5; }
            .text-xl { font-size: 1.25rem; }
            .font-semibold { font-weight: 600; }
        `;
        document.head.appendChild(style);
        
        // 初始化静态演示卡片（仅用于未登录时展示样式，不覆盖真实数据）
        function fillStaticDemo() {
            // 模拟加载数据
            document.getElementById('model-count').textContent = '12';
            document.getElementById('task-count').textContent = '5';
            document.getElementById('deployment-count').textContent = '8';
            
            // 填充模型卡片
            const modelsContainer = document.getElementById('models-container');
            if (modelsContainer) {
                modelsContainer.innerHTML = `
                    <div class="model-card">
                        <div class="model-header">
                            <div>
                                <div class="model-title">ResNet-50图像分类</div>
                                <div class="model-type">PyTorch · 图像分类</div>
                            </div>
                            <div class="model-status trained">已训练</div>
                        </div>
                        <div class="model-description">
                            深度残差网络，在ImageNet数据集上达到94.2%的准确率
                        </div>
                        <div class="model-meta">
                            <div class="meta-item">
                                <i class="fas fa-database"></i>
                                <span>ImageNet</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-weight-hanging"></i>
                                <span>2.3 GB</span>
                            </div>
                        </div>
                        <div class="model-accuracy">
                            <div class="accuracy-value">94.2%</div>
                            <div class="accuracy-label">测试准确率</div>
                        </div>
                        <div class="model-actions">
                            <button class="btn-sm btn-primary-sm" onclick="deployModel()">
                                <i class="fas fa-rocket"></i>
                                部署
                            </button>
                            <button class="btn-sm btn-outline-sm">
                                <i class="fas fa-chart-line"></i>
                                监控
                            </button>
                        </div>
                    </div>
                    
                    <div class="model-card">
                        <div class="model-header">
                            <div>
                                <div class="model-title">BERT文本情感分析</div>
                                <div class="model-type">TensorFlow · NLP</div>
                            </div>
                            <div class="model-status training">训练中</div>
                        </div>
                        <div class="model-description">
                            BERT预训练模型，用于中文文本情感分析与分类
                        </div>
                        <div class="model-meta">
                            <div class="meta-item">
                                <i class="fas fa-database"></i>
                                <span>中文评论</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-weight-hanging"></i>
                                <span>1.2 GB</span>
                            </div>
                        </div>
                        <div class="model-accuracy">
                            <div class="accuracy-value">87.5%</div>
                            <div class="accuracy-label">当前准确率</div>
                        </div>
                        <div class="model-actions">
                            <button class="btn-sm btn-primary-sm" onclick="showNotification('训练任务正在进行中')">
                                <i class="fas fa-chart-line"></i>
                                查看进度
                            </button>
                        </div>
                    </div>
                    
                    <div class="model-card">
                        <div class="model-header">
                            <div>
                                <div class="model-title">YOLOv5目标检测</div>
                                <div class="model-type">PyTorch · 目标检测</div>
                            </div>
                            <div class="model-status trained">已训练</div>
                        </div>
                        <div class="model-description">
                            实时目标检测模型，支持80个类别，检测速度达到140 FPS
                        </div>
                        <div class="model-meta">
                            <div class="meta-item">
                                <i class="fas fa-database"></i>
                                <span>COCO</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-weight-hanging"></i>
                                <span>890 MB</span>
                            </div>
                        </div>
                        <div class="model-accuracy">
                            <div class="accuracy-value">68.2</div>
                            <div class="accuracy-label">mAP得分</div>
                        </div>
                        <div class="model-actions">
                            <button class="btn-sm btn-primary-sm" onclick="deployModel()">
                                <i class="fas fa-rocket"></i>
                                部署
                            </button>
                            <button class="btn-sm btn-outline-sm">
                                <i class="fas fa-chart-line"></i>
                                监控
                            </button>
                        </div>
                    </div>
                `;
            }
            
            showNotification('演示数据加载完成！');
        }
        

        // 页面加载时自动检查登录状态
        document.addEventListener('DOMContentLoaded', function() {
            console.log('🎨 NeuralFlow AI管理平台已加载');
            console.log('👤 默认账号: admin / admin123');

            // 检查是否已登录
            if (authToken) {
                document.getElementById('login-page').style.display = 'none';
                document.getElementById('main-app').style.display = 'block';
                loadUserInfo();
                refreshDashboard();
            }

            // 初始化API状态
            checkAPIStatus();
        });

        async function checkAPIStatus() {
            try {
                const response = await fetch(`${API_BASE_URL}/health`);
                if (response.ok) {
                    const apiStatus = document.getElementById('api-status');
                    apiStatus.textContent = '在线';
                    apiStatus.classList.add('bg-success');
                }
            } catch (error) {
                const apiStatus = document.getElementById('api-status');
                apiStatus.textContent = '离线';
                apiStatus.style.background = 'var(--danger)';
                showNotification('API连接失败，请检查后端服务是否运行', 'error');
            }
        }

        // 各个功能的占位函数 - 用于快速操作按钮
        function startTraining() { showSection('training'); }
        function deployModel()   { showSection('deployment'); }

        function createTrainingTask() {
            // 跳转到模型管理，引导用户选择模型开始训练
            showSection('models');
            showNotification('请在下方选择要训练的模型，点击「开始训练」', 'info');
        }

        // 部署节 header 的"新建部署"：弹出已训练模型列表供选择
        async function createDeployment() {
            try {
                const models = await apiRequest('/api/models');
                const trainedModels = models.filter(m => m.status === 'trained' || m.status === 'deployed');
                if (trainedModels.length === 0) {
                    showNotification('暂无已训练模型，请先在模型管理页训练模型', 'info');
                    showSection('models');
                    return;
                }
                // 构建快速选择对话框
                const list = trainedModels.map(m =>
                    `<div onclick="deployModelById(${m.id}); closeModelPickerModal();" style="padding:12px 16px; border:1px solid #E5E7EB; border-radius:8px; cursor:pointer; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; transition:background 0.15s;" onmouseover="this.style.background='#F5F3FF'" onmouseout="this.style.background='#fff'">
                        <div>
                            <div style="font-weight:600; font-size:0.9rem; color:#111827;">${m.name}</div>
                            <div style="font-size:0.78rem; color:#9CA3AF;">${m.framework} · ${m.model_type} · 准确率 ${m.accuracy ? (m.accuracy*100).toFixed(1)+'%' : '—'}</div>
                        </div>
                        <span style="padding:3px 10px; border-radius:999px; font-size:0.75rem; font-weight:600; background:#D1FAE5; color:#065F46;">已训练</span>
                    </div>`
                ).join('');
                const modal = document.getElementById('model-picker-modal');
                document.getElementById('model-picker-list').innerHTML = list;
                modal.style.display = 'flex';
            } catch(e) {
                showNotification('加载模型列表失败', 'error');
            }
        }
        function closeModelPickerModal() {
            document.getElementById('model-picker-modal').style.display = 'none';
        }

        function saveWorkflow() {
            saveCurrentWorkflow();
        }

        function runWorkflow() {
            runCurrentWorkflow();
        }

        function clearWorkflow() {
            clearWfCanvas();
        }

        // ======================
        // 工作流设计器
        // ======================
        let wfNodes = [];
        let wfEdges = [];
        let wfNodeCounter = 0;
        let wfDragging = null;
        let wfDragOffset = {x:0, y:0};
        let wfSelectedNode = null;
        let currentWorkflowId = null;
        let wfExecPollingTimer = null;
        let connectingFrom = null;

        function switchWfTab(tab) {
            if (tab === 'list') {
                document.getElementById('wf-list-panel').style.display = 'block';
                document.getElementById('wf-designer-panel').style.display = 'none';
                loadWorkflowList();
            } else {
                document.getElementById('wf-list-panel').style.display = 'none';
                document.getElementById('wf-designer-panel').style.display = 'block';
            }
        }

        async function loadWorkflowList() {
            try {
                const workflows = await apiRequest('/api/workflows');
                const container = document.getElementById('wf-cards');
                if (!workflows || workflows.length === 0) {
                    container.innerHTML = `<div style="text-align:center; padding:40px; color:#9CA3AF; grid-column:1/-1;">
                        <i class="fas fa-project-diagram" style="font-size:2.5rem; margin-bottom:12px; display:block; opacity:0.4;"></i>
                        <div>还没有工作流，点击"新建工作流"开始设计</div>
                    </div>`;
                    return;
                }
                container.innerHTML = workflows.map(wf => `
                    <div style="background:#fff; border:1px solid #E5E7EB; border-radius:12px; padding:20px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
                            <div style="font-weight:600; font-size:0.95rem; color:#111827;">${wf.name}</div>
                            <span style="padding:2px 8px; border-radius:999px; font-size:0.75rem; background:${wf.status==='active'?'#D1FAE5':'#F3F4F6'}; color:${wf.status==='active'?'#065F46':'#6B7280'};">${wf.status}</span>
                        </div>
                        <div style="font-size:0.8rem; color:#6B7280; margin-bottom:12px;">${wf.description || '无描述'}</div>
                        <div style="display:flex; gap:16px; font-size:0.75rem; color:#9CA3AF; margin-bottom:16px;">
                            <span>🔗 ${(wf.definition && wf.definition.nodes) ? wf.definition.nodes.length : 0} 节点</span>
                            <span>▶ ${wf.execution_count || 0} 次执行</span>
                        </div>
                        <div style="display:flex; gap:8px;">
                            <button onclick="loadWorkflowIntoDesigner('${wf.workflow_id}')" style="flex:1; padding:6px; border:1px solid #6366F1; border-radius:6px; background:#fff; color:#6366F1; cursor:pointer; font-size:0.8rem;">编辑</button>
                            <button onclick="runWorkflowById('${wf.workflow_id}')" style="flex:1; padding:6px; border:none; border-radius:6px; background:#6366F1; color:#fff; cursor:pointer; font-size:0.8rem;">运行</button>
                            <button onclick="deleteWorkflow('${wf.workflow_id}')" style="padding:6px 10px; border:1px solid #FCA5A5; border-radius:6px; background:#fff; color:#EF4444; cursor:pointer; font-size:0.8rem;">🗑</button>
                        </div>
                    </div>
                `).join('');
            } catch (error) {
                document.getElementById('wf-cards').innerHTML = `<div style="text-align:center; padding:40px; color:#EF4444; grid-column:1/-1;">加载失败: ${error.message}</div>`;
            }
        }

        function newWorkflow() {
            currentWorkflowId = null;
            wfNodes = [];
            wfEdges = [];
            wfNodeCounter = 0;
            wfSelectedNode = null;
            document.getElementById('wf-name-input').value = '新建工作流';
            document.getElementById('wf-exec-panel').style.display = 'none';
            renderWfCanvas();
            switchWfTab('designer');
        }

        async function loadWorkflowIntoDesigner(workflowId) {
            try {
                const wf = await apiRequest('/api/workflows/' + workflowId);
                currentWorkflowId = workflowId;
                document.getElementById('wf-name-input').value = wf.name;
                const def = wf.definition || {nodes:[], edges:[]};
                wfNodes = (def.nodes || []).map(n => ({
                    id: n.id, type: n.type, label: n.label,
                    color: wfNodeColor(n.type), x: n.x || 100, y: n.y || 100
                }));
                wfEdges = def.edges || [];
                wfNodeCounter = wfNodes.length;
                switchWfTab('designer');
                renderWfCanvas();
            } catch(e) {
                showNotification('加载工作流失败: ' + e.message, 'error');
            }
        }

        function wfNodeColor(type) {
            if (type === 'data_input' || type === 'data_transform') return '#3B82F6';
            if (type === 'ai_model' || type === 'ai_train') return '#8B5CF6';
            if (type === 'processor' || type === 'aggregator') return '#F59E0B';
            return '#10B981';
        }

        function addWfNode(type, label, color) {
            const hint = document.getElementById('wf-canvas-hint');
            if (hint) hint.style.display = 'none';
            const col = wfNodeCounter % 3;
            const row = Math.floor(wfNodeCounter / 3);
            const x = 40 + col * 180;
            const y = 30 + row * 110;
            const id = 'n' + (++wfNodeCounter);
            wfNodes.push({id, type, label, color, x, y});
            renderWfCanvas();
        }

        function renderWfCanvas() {
            const canvas = document.getElementById('wf-canvas');
            const svg = document.getElementById('wf-svg');
            if (!canvas || !svg) return;

            Array.from(canvas.querySelectorAll('.wf-node')).forEach(el => el.remove());
            // 更新或清除连线模式提示条
            let connectBar = document.getElementById('wf-connect-bar');
            if (connectingFrom) {
                const srcNode = wfNodes.find(n => n.id === connectingFrom);
                if (!connectBar) {
                    connectBar = document.createElement('div');
                    connectBar.id = 'wf-connect-bar';
                    connectBar.style.cssText = 'position:absolute; top:8px; left:50%; transform:translateX(-50%); background:#6366F1; color:#fff; padding:6px 16px; border-radius:20px; font-size:0.78rem; font-weight:600; z-index:100; display:flex; align-items:center; gap:10px; box-shadow:0 2px 8px rgba(99,102,241,0.4);';
                    canvas.appendChild(connectBar);
                }
                connectBar.innerHTML = `<span>🔗 正在从 <strong>${srcNode ? srcNode.label : connectingFrom}</strong> 连线，点击目标节点的 ● 端口完成</span><button onclick="cancelWfConnect(event)" style="background:rgba(255,255,255,0.25); border:none; color:#fff; border-radius:12px; padding:2px 10px; cursor:pointer; font-size:0.75rem;">✕ 取消</button>`;
            } else if (connectBar) {
                connectBar.remove();
            }

            // 渲染边（SVG贝塞尔曲线）
            const NODE_W = 140, NODE_H = 48;
            const lines = wfEdges.map(e => {
                const from = wfNodes.find(n => n.id === e.from);
                const to = wfNodes.find(n => n.id === e.to);
                if (!from || !to) return '';
                const x1 = from.x + NODE_W;  // 源节点右边中心
                const y1 = from.y + NODE_H / 2;
                const x2 = to.x;             // 目标节点左边中心
                const y2 = to.y + NODE_H / 2;
                const cx = (x1 + x2) / 2;
                return `<path d="M${x1},${y1} C${cx},${y1} ${cx},${y2} ${x2},${y2}" stroke="#6366F1" stroke-width="2.5" fill="none" stroke-dasharray="none" marker-end="url(#arrowhead)" opacity="0.85"/>`;
            }).join('');
            svg.innerHTML = `<defs>
                <marker id="arrowhead" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto">
                    <polygon points="0 0, 9 3.5, 0 7" fill="#6366F1"/>
                </marker>
            </defs>${lines}`;

            const NODE_W_CSS = NODE_W + 'px';
            wfNodes.forEach(node => {
                const el = document.createElement('div');
                el.className = 'wf-node';
                el.dataset.id = node.id;
                const isSelected = wfSelectedNode === node.id;
                const isConnecting = connectingFrom === node.id;
                let borderStyle = '2px solid ' + node.color;
                let extraStyle = '';
                if (isSelected) extraStyle += `box-shadow:0 0 0 3px ${node.color}55;`;
                if (isConnecting) {
                    borderStyle = '3px solid #6366F1';
                    extraStyle += 'box-shadow:0 0 0 4px rgba(99,102,241,0.35); animation:wf-pulse 1.2s infinite;';
                }
                el.style.cssText = `position:absolute; left:${node.x}px; top:${node.y}px; width:${NODE_W_CSS}; height:${NODE_H}px; background:${node.color}18; border:${borderStyle}; border-radius:10px; padding:0 14px; cursor:grab; user-select:none; z-index:10; display:flex; flex-direction:column; justify-content:center; ${extraStyle}`;
                // 右侧连接端口圆圈
                const portStyle = connectingFrom && connectingFrom !== node.id
                    ? `background:#6366F1; transform:translateY(-50%) scale(1.3); box-shadow:0 0 0 3px rgba(99,102,241,0.3);`
                    : `background:${node.color};`;
                el.innerHTML = `
                    <div style="font-size:0.78rem; font-weight:600; color:${node.color}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${node.label}</div>
                    <div style="font-size:0.65rem; color:#9CA3AF; margin-top:1px;">${node.type}</div>
                    <div class="wf-port-btn" title="点击连线" onclick="connectNodeFrom('${node.id}',event)" style="position:absolute; right:-9px; top:50%; ${portStyle} transform:translateY(-50%); width:18px; height:18px; border-radius:50%; border:2px solid #fff; cursor:crosshair; z-index:30; box-shadow:0 1px 4px rgba(0,0,0,0.25); transition:all 0.15s;"></div>
                `;

                el.addEventListener('mousedown', ev => {
                    if (ev.target.classList.contains('wf-port-btn')) return;
                    // 如果在连线模式，点击节点体本身也可以作为目标
                    if (connectingFrom && connectingFrom !== node.id) {
                        wfEdges.push({from: connectingFrom, to: node.id});
                        connectingFrom = null;
                        renderWfCanvas();
                        showNotification('连线已添加', 'success');
                        return;
                    }
                    wfDragging = node.id;
                    const rect = canvas.getBoundingClientRect();
                    wfDragOffset.x = ev.clientX - rect.left - node.x;
                    wfDragOffset.y = ev.clientY - rect.top - node.y;
                    ev.preventDefault();
                });

                el.addEventListener('click', ev => {
                    if (ev.target.classList.contains('wf-port-btn')) return;
                    if (connectingFrom) return; // 连线模式下由mousedown处理
                    wfSelectedNode = node.id;
                    showWfNodeProps(node);
                    renderWfCanvas();
                });

                canvas.appendChild(el);
            });

            canvas.onmousemove = ev => {
                if (!wfDragging) return;
                const rect = canvas.getBoundingClientRect();
                const node = wfNodes.find(n => n.id === wfDragging);
                if (node) {
                    node.x = Math.max(0, ev.clientX - rect.left - wfDragOffset.x);
                    node.y = Math.max(0, ev.clientY - rect.top - wfDragOffset.y);
                    renderWfCanvas();
                }
            };
            canvas.onmouseup = () => { wfDragging = null; };
            canvas.onmouseleave = () => { wfDragging = null; };
        }

        function cancelWfConnect(ev) {
            if (ev) ev.stopPropagation();
            connectingFrom = null;
            renderWfCanvas();
        }

        // Escape 键取消连线
        document.addEventListener('keydown', ev => {
            if (ev.key === 'Escape' && connectingFrom) {
                cancelWfConnect();
            }
        });

        function connectNodeFrom(fromId, ev) {
            ev.stopPropagation();
            if (!connectingFrom) {
                connectingFrom = fromId;
                renderWfCanvas();
            } else if (connectingFrom === fromId) {
                // 点击同一节点取消
                connectingFrom = null;
                renderWfCanvas();
            } else {
                // 连接到目标节点
                // 防止重复连线
                const exists = wfEdges.some(e => e.from === connectingFrom && e.to === fromId);
                if (!exists) {
                    wfEdges.push({from: connectingFrom, to: fromId});
                    showNotification('连线已添加', 'success');
                } else {
                    showNotification('连线已存在', 'info');
                }
                connectingFrom = null;
                renderWfCanvas();
            }
        }

        function showWfNodeProps(node) {
            document.getElementById('wf-props-content').innerHTML =
                '<div style="margin-bottom:8px;"><strong>ID:</strong> '+node.id+'</div>' +
                '<div style="margin-bottom:8px;"><strong>类型:</strong> '+node.type+'</div>' +
                '<div style="margin-bottom:8px;"><strong>标签:</strong><br><input value="'+node.label+'" onchange="updateNodeLabel(\''+node.id+'\',this.value)" style="width:100%; padding:4px 6px; border:1px solid #D1D5DB; border-radius:4px; font-size:0.8rem; margin-top:4px; box-sizing:border-box;" /></div>' +
                '<div style="margin-top:12px;"><button onclick="deleteWfNode(\''+node.id+'\')" style="width:100%; padding:6px; border:1px solid #FCA5A5; border-radius:6px; background:#fff; color:#EF4444; cursor:pointer; font-size:0.8rem;">🗑 删除节点</button></div>';
        }

        function updateNodeLabel(id, newLabel) {
            const node = wfNodes.find(n => n.id === id);
            if (node) { node.label = newLabel; renderWfCanvas(); }
        }

        function deleteWfNode(id) {
            wfNodes = wfNodes.filter(n => n.id !== id);
            wfEdges = wfEdges.filter(e => e.from !== id && e.to !== id);
            if (wfSelectedNode === id) wfSelectedNode = null;
            document.getElementById('wf-props-content').innerHTML = '点击节点查看属性';
            renderWfCanvas();
        }

        function clearWfCanvas() {
            wfNodes = [];
            wfEdges = [];
            wfNodeCounter = 0;
            wfSelectedNode = null;
            connectingFrom = null;
            document.getElementById('wf-props-content').innerHTML = '点击节点查看属性';
            const hint = document.getElementById('wf-canvas-hint');
            if (hint) hint.style.display = 'block';
            renderWfCanvas();
            showNotification('画布已清空', 'info');
        }

        async function saveCurrentWorkflow() {
            const name = document.getElementById('wf-name-input').value.trim() || '未命名工作流';
            const definition = {
                nodes: wfNodes.map(n => ({id:n.id, type:n.type, label:n.label, x:n.x, y:n.y})),
                edges: wfEdges
            };
            try {
                if (currentWorkflowId) {
                    await apiRequest('/api/workflows/' + currentWorkflowId, {
                        method: 'PUT',
                        body: JSON.stringify({name, definition})
                    });
                } else {
                    const wf = await apiRequest('/api/workflows', {
                        method: 'POST',
                        body: JSON.stringify({name, description:'', definition})
                    });
                    currentWorkflowId = wf.workflow_id;
                }
                showNotification('工作流已保存', 'success');
            } catch(e) {
                showNotification('保存失败: ' + e.message, 'error');
            }
        }

        async function runCurrentWorkflow() {
            if (!currentWorkflowId) {
                await saveCurrentWorkflow();
            }
            if (!currentWorkflowId) { showNotification('请先保存工作流', 'error'); return; }
            await runWorkflowById(currentWorkflowId);
        }

        async function runWorkflowById(workflowId) {
            try {
                const exec = await apiRequest('/api/workflows/' + workflowId + '/run', {
                    method: 'POST',
                    body: JSON.stringify({ input_data: {} })
                });
                const panel = document.getElementById('wf-exec-panel');
                if (panel) {
                    panel.style.display = 'block';
                    document.getElementById('wf-exec-progress').style.width = '0%';
                    document.getElementById('wf-exec-status-badge').textContent = '运行中';
                    document.getElementById('wf-exec-status-badge').style.background = '#DBEAFE';
                    document.getElementById('wf-exec-status-badge').style.color = '#1D4ED8';
                    document.getElementById('wf-exec-log').textContent = '执行启动中...\n';
                }
                showNotification('工作流执行已启动', 'success');
                if (document.getElementById('wf-designer-panel') && document.getElementById('wf-designer-panel').style.display === 'none') {
                    switchWfTab('designer');
                }
                pollWfExecution(exec.execution_id);
            } catch(e) {
                showNotification('运行失败: ' + e.message, 'error');
            }
        }

        async function pollWfExecution(execId) {
            if (wfExecPollingTimer) clearInterval(wfExecPollingTimer);
            wfExecPollingTimer = setInterval(async () => {
                try {
                    const exec = await apiRequest('/api/executions/' + execId);
                    const progressEl = document.getElementById('wf-exec-progress');
                    const logEl = document.getElementById('wf-exec-log');
                    const badge = document.getElementById('wf-exec-status-badge');
                    if (progressEl) progressEl.style.width = (exec.progress || 0) + '%';
                    if (logEl && exec.execution_log && exec.execution_log.length > 0) {
                        logEl.textContent = exec.execution_log.map(l => '[' + (l.timestamp||'').slice(11,19) + '] ' + l.message).join('\n');
                        logEl.scrollTop = logEl.scrollHeight;
                    }
                    if (exec.status === 'completed') {
                        clearInterval(wfExecPollingTimer);
                        if (badge) { badge.textContent = '已完成'; badge.style.background = '#D1FAE5'; badge.style.color = '#065F46'; }
                        if (progressEl) progressEl.style.width = '100%';
                        showNotification('工作流执行完成！', 'success');
                    } else if (exec.status === 'failed') {
                        clearInterval(wfExecPollingTimer);
                        if (badge) { badge.textContent = '失败'; badge.style.background = '#FEE2E2'; badge.style.color = '#991B1B'; }
                        showNotification('工作流执行失败', 'error');
                    }
                } catch(e) {
                    clearInterval(wfExecPollingTimer);
                }
            }, 2000);
        }

        async function deleteWorkflow(workflowId) {
            showConfirm('删除工作流', '确定要删除这个工作流吗？此操作不可撤销。', async () => {
                try {
                    await apiRequest('/api/workflows/' + workflowId, {method:'DELETE'});
                    showNotification('工作流已删除', 'success');
                    loadWorkflowList();
                } catch(e) {
                    showNotification('删除失败: ' + e.message, 'error');
                }
            });
        }

        // ======================
        // 系统监控
        // ======================
        let monitoringPollingTimer = null;
        let monChartData = {cpu: [], mem: []};

        async function loadMonitoring() {
            try {
                const data = await apiRequest('/api/monitoring/metrics');
                const current = data.current || data;
                const history = data.history || [];

                // 更新卡片
                const setCard = (id, barId, val) => {
                    const el = document.getElementById(id);
                    const bar = document.getElementById(barId);
                    if (el) el.textContent = (typeof val === 'number' ? val.toFixed(1) : '--') + '%';
                    if (bar) bar.style.width = Math.min(100, val || 0) + '%';
                };
                setCard('mon-cpu-val', 'mon-cpu-bar', current.cpu_usage);
                setCard('mon-mem-val', 'mon-mem-bar', current.memory_usage);
                setCard('mon-disk-val', 'mon-disk-bar', current.disk_usage);

                const netVal = document.getElementById('mon-net-val');
                const netIn = document.getElementById('mon-net-in');
                const netOut = document.getElementById('mon-net-out');
                if (netVal) netVal.textContent = ((current.network_in || 0) + (current.network_out || 0)).toFixed(3);
                if (netIn) netIn.textContent = (current.network_in || 0).toFixed(3);
                if (netOut) netOut.textContent = (current.network_out || 0).toFixed(3);

                // 更新历史图表数据
                if (history.length > 0) {
                    const sorted = [...history].reverse();
                    monChartData.cpu = sorted.map(m => m.cpu_usage || 0);
                    monChartData.mem = sorted.map(m => m.memory_usage || 0);
                } else {
                    monChartData.cpu.push(current.cpu_usage || 0);
                    monChartData.mem.push(current.memory_usage || 0);
                    if (monChartData.cpu.length > 60) { monChartData.cpu.shift(); monChartData.mem.shift(); }
                }
                drawMonChart();

                // 加载部署健康
                loadMonDeployments();
                // 加载系统信息
                loadMonSysInfo();

            } catch(e) {
                showNotification('监控数据加载失败: ' + e.message, 'error');
            }
        }

        function drawMonChart() {
            const canvas = document.getElementById('mon-chart');
            if (!canvas) return;
            const ctx = canvas.getContext('2d');
            const w = canvas.offsetWidth || 600;
            canvas.width = w;
            const h = canvas.height;
            ctx.clearRect(0, 0, w, h);

            const data = monChartData;
            const n = Math.max(data.cpu.length, data.mem.length, 2);
            const padL = 36, padR = 10, padT = 10, padB = 24;
            const pw = w - padL - padR, ph = h - padT - padB;

            // Grid
            ctx.strokeStyle = '#F3F4F6';
            ctx.lineWidth = 1;
            for (let i = 0; i <= 4; i++) {
                const y = padT + (ph / 4) * i;
                ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke();
                ctx.fillStyle = '#9CA3AF';
                ctx.font = '10px sans-serif';
                ctx.textAlign = 'right';
                ctx.fillText((100 - i * 25) + '%', padL - 4, y + 3);
            }

            const drawLine = (arr, color) => {
                if (!arr || arr.length < 2) return;
                ctx.beginPath();
                ctx.strokeStyle = color;
                ctx.lineWidth = 2;
                arr.forEach((v, i) => {
                    const x = padL + (i / (n - 1)) * pw;
                    const y = padT + ph - (v / 100) * ph;
                    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
                });
                ctx.stroke();

                // Fill
                ctx.globalAlpha = 0.08;
                ctx.fillStyle = color;
                ctx.lineTo(padL + ((arr.length - 1) / (n - 1)) * pw, padT + ph);
                ctx.lineTo(padL, padT + ph);
                ctx.closePath();
                ctx.fill();
                ctx.globalAlpha = 1;
            };

            drawLine(data.cpu, '#6366F1');
            drawLine(data.mem, '#10B981');
        }

        async function loadMonDeployments() {
            try {
                const deployments = await apiRequest('/api/deployments');
                const tbody = document.getElementById('mon-deployments');
                if (!tbody) return;
                if (!deployments || deployments.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="4" style="padding:16px; text-align:center; color:#9CA3AF;">暂无部署</td></tr>';
                    return;
                }
                tbody.innerHTML = deployments.map(d => {
                    const hc = d.health_status === 'healthy' ? '#10B981' : d.health_status === 'unhealthy' ? '#EF4444' : '#9CA3AF';
                    const hl = d.health_status === 'healthy' ? '健康' : d.health_status === 'unhealthy' ? '异常' : '未知';
                    return '<tr style="border-bottom:1px solid #F3F4F6;">' +
                        '<td style="padding:8px;">' + d.name + '</td>' +
                        '<td style="padding:8px;"><span class="model-status ' + d.status + '">' + getStatusText(d.status) + '</span></td>' +
                        '<td style="padding:8px; color:' + hc + '; font-weight:600;">● ' + hl + '</td>' +
                        '<td style="padding:8px;">' + d.replicas + '</td>' +
                        '</tr>';
                }).join('');
            } catch(e) {}
        }

        async function loadMonSysInfo() {
            try {
                const info = await apiRequest('/api/system/info');
                const el = document.getElementById('mon-sysinfo');
                if (!el) return;
                const health = info.system_health || {};
                const services = [
                    {key:'api', label:'API 服务'},
                    {key:'database', label:'数据库'},
                    {key:'training_service', label:'训练服务'},
                    {key:'deployment_service', label:'部署服务'}
                ];
                el.innerHTML = services.map(s => {
                    const status = health[s.key] || 'unknown';
                    const color = status === 'healthy' ? '#10B981' : '#EF4444';
                    const label = status === 'healthy' ? '正常' : '异常';
                    return '<div style="display:flex; justify-content:space-between; align-items:center; padding:10px 14px; background:#F9FAFB; border-radius:8px;">' +
                        '<span style="font-size:0.875rem; color:#374151;">' + s.label + '</span>' +
                        '<span style="padding:3px 10px; border-radius:999px; font-size:0.75rem; background:' + color + '15; color:' + color + '; font-weight:600;">● ' + label + '</span>' +
                        '</div>';
                }).join('');

                // Also update counts
                const counts = info.counts || {};
                const active = info.active || {};
            } catch(e) {}
        }

        function startMonitoringPolling() {
            if (monitoringPollingTimer) clearInterval(monitoringPollingTimer);
            monitoringPollingTimer = setInterval(() => {
                const section = document.getElementById('monitoring-section');
                if (section && !section.classList.contains('d-none')) {
                    loadMonitoring();
                } else {
                    clearInterval(monitoringPollingTimer);
                    monitoringPollingTimer = null;
                }
            }, 10000);
        }

        function initModuleSection(sectionName) {
            // reserved for future module extensions
        }
