/**
 * 工作流设计器 JavaScript 模块
 * 提供工作流可视化设计功能
 */

// 工作流设计器类
class WorkflowDesigner {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.nodes = [];
        this.edges = [];
        this.selectedNode = null;
        this.isDragging = false;
        this.dragOffset = { x: 0, y: 0 };

        this.init();
    }

    /**
     * 初始化设计器
     */
    init() {
        if (!this.canvas) {
            console.error('Canvas element not found');
            return;
        }

        // 绑定事件
        this.canvas.addEventListener('mousedown', this.onMouseDown.bind(this));
        this.canvas.addEventListener('mousemove', this.onMouseMove.bind(this));
        this.canvas.addEventListener('mouseup', this.onMouseUp.bind(this));

        // 渲染画布
        this.render();
    }

    /**
     * 添加节点
     */
    addNode(type, label, x, y) {
        const node = {
            id: `node_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
            type: type,
            label: label,
            position: { x: x || 100, y: y || 100 },
            config: {}
        };

        this.nodes.push(node);
        this.render();
        return node;
    }

    /**
     * 添加边
     */
    addEdge(sourceId, targetId) {
        const edge = {
            id: `edge_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
            source: sourceId,
            target: targetId
        };

        this.edges.push(edge);
        this.render();
        return edge;
    }

    /**
     * 删除节点
     */
    deleteNode(nodeId) {
        // 删除节点
        this.nodes = this.nodes.filter(n => n.id !== nodeId);

        // 删除相关的边
        this.edges = this.edges.filter(e => e.source !== nodeId && e.target !== nodeId);

        this.render();
    }

    /**
     * 删除边
     */
    deleteEdge(edgeId) {
        this.edges = this.edges.filter(e => e.id !== edgeId);
        this.render();
    }

    /**
     * 清空画布
     */
    clear() {
        this.nodes = [];
        this.edges = [];
        this.selectedNode = null;
        this.render();
    }

    /**
     * 获取工作流定义
     */
    getDefinition() {
        return {
            nodes: this.nodes,
            edges: this.edges
        };
    }

    /**
     * 加载工作流定义
     */
    loadDefinition(definition) {
        if (definition && definition.nodes && definition.edges) {
            this.nodes = definition.nodes;
            this.edges = definition.edges;
            this.render();
        }
    }

    /**
     * 鼠标按下事件
     */
    onMouseDown(e) {
        const rect = this.canvas.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;

        // 检查是否点击了节点
        for (let node of this.nodes) {
            if (this.isPointInNode(x, y, node)) {
                this.selectedNode = node;
                this.isDragging = true;
                this.dragOffset = {
                    x: x - node.position.x,
                    y: y - node.position.y
                };
                break;
            }
        }
    }

    /**
     * 鼠标移动事件
     */
    onMouseMove(e) {
        if (this.isDragging && this.selectedNode) {
            const rect = this.canvas.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;

            this.selectedNode.position.x = x - this.dragOffset.x;
            this.selectedNode.position.y = y - this.dragOffset.y;

            this.render();
        }
    }

    /**
     * 鼠标释放事件
     */
    onMouseUp(e) {
        this.isDragging = false;
        this.selectedNode = null;
    }

    /**
     * 检查点是否在节点内
     */
    isPointInNode(x, y, node) {
        const nodeWidth = 150;
        const nodeHeight = 60;
        return x >= node.position.x && x <= node.position.x + nodeWidth &&
               y >= node.position.y && y <= node.position.y + nodeHeight;
    }

    /**
     * 渲染画布
     */
    render() {
        if (!this.canvas) return;

        // 清空画布
        this.canvas.innerHTML = '';

        // 渲染边
        this.edges.forEach(edge => {
            const sourceNode = this.nodes.find(n => n.id === edge.source);
            const targetNode = this.nodes.find(n => n.id === edge.target);

            if (sourceNode && targetNode) {
                this.renderEdge(sourceNode, targetNode);
            }
        });

        // 渲染节点
        this.nodes.forEach(node => {
            this.renderNode(node);
        });
    }

    /**
     * 渲染节点
     */
    renderNode(node) {
        const nodeEl = document.createElement('div');
        nodeEl.className = 'workflow-node';
        nodeEl.style.left = node.position.x + 'px';
        nodeEl.style.top = node.position.y + 'px';
        nodeEl.dataset.nodeId = node.id;

        // 节点类型样式
        const typeColors = {
            'data_input': '#667EEA',
            'ai_model': '#10B981',
            'processor': '#F59E0B',
            'output': '#1F2937'
        };

        nodeEl.style.borderColor = typeColors[node.type] || '#6B7280';

        nodeEl.innerHTML = `
            <div class="node-header" style="background: ${typeColors[node.type] || '#6B7280'}">
                <span class="node-type">${this.getNodeTypeLabel(node.type)}</span>
                <button class="node-delete" onclick="workflowDesigner.deleteNode('${node.id}')">×</button>
            </div>
            <div class="node-body">
                <div class="node-label">${node.label}</div>
            </div>
        `;

        this.canvas.appendChild(nodeEl);
    }

    /**
     * 渲染边
     */
    renderEdge(sourceNode, targetNode) {
        const edgeEl = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        edgeEl.className = 'workflow-edge';
        edgeEl.style.position = 'absolute';
        edgeEl.style.pointerEvents = 'none';
        edgeEl.style.zIndex = '0';

        const x1 = sourceNode.position.x + 150;  // 节点宽度
        const y1 = sourceNode.position.y + 30;   // 节点高度的一半
        const x2 = targetNode.position.x;
        const y2 = targetNode.position.y + 30;

        const minX = Math.min(x1, x2);
        const minY = Math.min(y1, y2);
        const width = Math.abs(x2 - x1);
        const height = Math.abs(y2 - y1);

        edgeEl.style.left = minX + 'px';
        edgeEl.style.top = minY + 'px';
        edgeEl.setAttribute('width', width);
        edgeEl.setAttribute('height', height);

        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', x1 - minX);
        line.setAttribute('y1', y1 - minY);
        line.setAttribute('x2', x2 - minX);
        line.setAttribute('y2', y2 - minY);
        line.setAttribute('stroke', '#6B7280');
        line.setAttribute('stroke-width', '2');

        edgeEl.appendChild(line);
        this.canvas.appendChild(edgeEl);
    }

    /**
     * 获取节点类型标签
     */
    getNodeTypeLabel(type) {
        const labels = {
            'data_input': '数据输入',
            'ai_model': 'AI模型',
            'processor': '处理器',
            'output': '输出'
        };
        return labels[type] || type;
    }
}

// 工作流管理器
class WorkflowManager {
    constructor(apiBaseUrl) {
        this.apiBaseUrl = apiBaseUrl;
    }

    /**
     * 创建工作流
     */
    async createWorkflow(name, description, definition) {
        const response = await fetch(`${this.apiBaseUrl}/api/workflows`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.getToken()}`
            },
            body: JSON.stringify({
                name: name,
                description: description,
                definition: definition
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '创建工作流失败');
        }

        return await response.json();
    }

    /**
     * 获取工作流列表
     */
    async getWorkflows() {
        const response = await fetch(`${this.apiBaseUrl}/api/workflows`, {
            headers: {
                'Authorization': `Bearer ${this.getToken()}`
            }
        });

        if (!response.ok) {
            throw new Error('获取工作流列表失败');
        }

        return await response.json();
    }

    /**
     * 获取工作流详情
     */
    async getWorkflow(workflowId) {
        const response = await fetch(`${this.apiBaseUrl}/api/workflows/${workflowId}`, {
            headers: {
                'Authorization': `Bearer ${this.getToken()}`
            }
        });

        if (!response.ok) {
            throw new Error('获取工作流详情失败');
        }

        return await response.json();
    }

    /**
     * 运行工作流
     */
    async runWorkflow(workflowId, inputData = null) {
        const response = await fetch(`${this.apiBaseUrl}/api/workflows/${workflowId}/run`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.getToken()}`
            },
            body: JSON.stringify({
                input_data: inputData
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '运行工作流失败');
        }

        return await response.json();
    }

    /**
     * 获取执行详情
     */
    async getExecution(executionId) {
        const response = await fetch(`${this.apiBaseUrl}/api/executions/${executionId}`, {
            headers: {
                'Authorization': `Bearer ${this.getToken()}`
            }
        });

        if (!response.ok) {
            throw new Error('获取执行详情失败');
        }

        return await response.json();
    }

    /**
     * 删除工作流
     */
    async deleteWorkflow(workflowId) {
        const response = await fetch(`${this.apiBaseUrl}/api/workflows/${workflowId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${this.getToken()}`
            }
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '删除工作流失败');
        }

        return await response.json();
    }

    /**
     * 获取Token
     */
    getToken() {
        return localStorage.getItem('token');
    }
}

// 导出到全局
window.WorkflowDesigner = WorkflowDesigner;
window.WorkflowManager = WorkflowManager;
