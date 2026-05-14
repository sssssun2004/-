/**
 * 表单验证工具模块
 * 提供前端表单验证功能
 */

/**
 * 验证规则定义
 */
const ValidationRules = {
    // 模型名称验证
    modelName: {
        required: true,
        minLength: 1,
        maxLength: 200,
        message: '模型名称必须在1-200个字符之间'
    },

    // 框架验证
    framework: {
        required: true,
        enum: ['pytorch', 'tensorflow', 'onnx', 'keras', 'mxnet'],
        message: '请选择有效的深度学习框架'
    },

    // 模型类型验证
    modelType: {
        required: true,
        enum: ['classification', 'detection', 'segmentation', 'nlp', 'generative'],
        message: '请选择有效的模型类型'
    },

    // 训练任务名称验证
    taskName: {
        required: true,
        minLength: 1,
        maxLength: 200,
        message: '任务名称必须在1-200个字符之间'
    },

    // 训练轮次验证
    epochs: {
        required: true,
        min: 1,
        max: 1000,
        type: 'number',
        message: '训练轮次必须在1-1000之间'
    },

    // GPU数量验证
    gpuCount: {
        required: false,
        min: 0,
        max: 8,
        type: 'number',
        message: 'GPU数量必须在0-8之间'
    },

    // 批次大小验证
    batchSize: {
        required: false,
        min: 1,
        max: 1024,
        type: 'number',
        message: '批次大小必须在1-1024之间'
    },

    // 学习率验证
    learningRate: {
        required: false,
        min: 0.000001,
        max: 1.0,
        type: 'number',
        message: '学习率必须在0.000001-1.0之间'
    },

    // 部署名称验证
    deploymentName: {
        required: true,
        minLength: 1,
        maxLength: 200,
        message: '部署名称必须在1-200个字符之间'
    },

    // 副本数量验证
    replicas: {
        required: true,
        min: 1,
        max: 10,
        type: 'number',
        message: '副本数量必须在1-10之间'
    },

    // 端口验证
    port: {
        required: true,
        min: 1024,
        max: 65535,
        type: 'number',
        message: '端口号必须在1024-65535之间'
    }
};

/**
 * 表单验证器类
 */
class FormValidator {
    /**
     * 验证单个字段
     * @param {string} value - 字段值
     * @param {object} rule - 验证规则
     * @returns {object} - {valid: boolean, message: string}
     */
    static validateField(value, rule) {
        // 必填验证
        if (rule.required && (!value || value.toString().trim() === '')) {
            return {
                valid: false,
                message: rule.message || '此字段为必填项'
            };
        }

        // 如果不是必填且值为空，跳过其他验证
        if (!rule.required && (!value || value.toString().trim() === '')) {
            return { valid: true };
        }

        // 类型验证
        if (rule.type === 'number') {
            const num = parseFloat(value);
            if (isNaN(num)) {
                return {
                    valid: false,
                    message: '请输入有效的数字'
                };
            }
            value = num;
        }

        // 最小值验证
        if (rule.min !== undefined) {
            if (rule.type === 'number' && value < rule.min) {
                return {
                    valid: false,
                    message: rule.message || `值不能小于${rule.min}`
                };
            }
        }

        // 最大值验证
        if (rule.max !== undefined) {
            if (rule.type === 'number' && value > rule.max) {
                return {
                    valid: false,
                    message: rule.message || `值不能大于${rule.max}`
                };
            }
        }

        // 最小长度验证
        if (rule.minLength !== undefined) {
            if (value.toString().length < rule.minLength) {
                return {
                    valid: false,
                    message: rule.message || `长度不能小于${rule.minLength}个字符`
                };
            }
        }

        // 最大长度验证
        if (rule.maxLength !== undefined) {
            if (value.toString().length > rule.maxLength) {
                return {
                    valid: false,
                    message: rule.message || `长度不能超过${rule.maxLength}个字符`
                };
            }
        }

        // 枚举值验证
        if (rule.enum && Array.isArray(rule.enum)) {
            if (!rule.enum.includes(value)) {
                return {
                    valid: false,
                    message: rule.message || `请选择有效的选项`
                };
            }
        }

        return { valid: true };
    }

    /**
     * 验证整个表单
     * @param {object} formData - 表单数据
     * @param {object} rules - 验证规则映射
     * @returns {object} - {valid: boolean, errors: object}
     */
    static validateForm(formData, rules) {
        const errors = {};
        let valid = true;

        for (const [field, rule] of Object.entries(rules)) {
            const result = this.validateField(formData[field], rule);
            if (!result.valid) {
                errors[field] = result.message;
                valid = false;
            }
        }

        return { valid, errors };
    }

    /**
     * 显示字段错误
     * @param {string} fieldId - 字段ID
     * @param {string} message - 错误消息
     */
    static showFieldError(fieldId, message) {
        const field = document.getElementById(fieldId);
        if (!field) return;

        // 移除旧的错误提示
        const oldError = field.parentElement.querySelector('.field-error');
        if (oldError) {
            oldError.remove();
        }

        // 添加错误样式
        field.classList.add('error');

        // 创建错误提示
        const errorDiv = document.createElement('div');
        errorDiv.className = 'field-error';
        errorDiv.textContent = message;
        errorDiv.style.color = '#EF4444';
        errorDiv.style.fontSize = '12px';
        errorDiv.style.marginTop = '4px';

        field.parentElement.appendChild(errorDiv);
    }

    /**
     * 清除字段错误
     * @param {string} fieldId - 字段ID
     */
    static clearFieldError(fieldId) {
        const field = document.getElementById(fieldId);
        if (!field) return;

        // 移除错误样式
        field.classList.remove('error');

        // 移除错误提示
        const errorDiv = field.parentElement.querySelector('.field-error');
        if (errorDiv) {
            errorDiv.remove();
        }
    }

    /**
     * 清除所有字段错误
     * @param {array} fieldIds - 字段ID数组
     */
    static clearAllErrors(fieldIds) {
        fieldIds.forEach(fieldId => this.clearFieldError(fieldId));
    }

    /**
     * 显示所有表单错误
     * @param {object} errors - 错误对象
     */
    static showFormErrors(errors) {
        for (const [field, message] of Object.entries(errors)) {
            this.showFieldError(field, message);
        }
    }
}

/**
 * 加载状态管理
 */
class LoadingManager {
    /**
     * 显示按钮加载状态
     * @param {string} buttonId - 按钮ID
     * @param {string} loadingText - 加载文本
     */
    static showButtonLoading(buttonId, loadingText = '处理中...') {
        const button = document.getElementById(buttonId);
        if (!button) return;

        // 保存原始文本
        button.dataset.originalText = button.innerHTML;

        // 禁用按钮并显示加载状态
        button.disabled = true;
        button.innerHTML = `
            <i class="fas fa-spinner fa-spin"></i>
            <span style="margin-left: 8px;">${loadingText}</span>
        `;
    }

    /**
     * 隐藏按钮加载状态
     * @param {string} buttonId - 按钮ID
     */
    static hideButtonLoading(buttonId) {
        const button = document.getElementById(buttonId);
        if (!button) return;

        // 恢复按钮状态
        button.disabled = false;
        button.innerHTML = button.dataset.originalText || '提交';
    }

    /**
     * 显示页面加载状态
     * @param {string} containerId - 容器ID
     * @param {string} message - 加载消息
     */
    static showPageLoading(containerId, message = '加载中...') {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = `
            <div style="text-align: center; padding: 60px 20px;">
                <i class="fas fa-spinner fa-spin" style="font-size: 48px; color: #6366F1;"></i>
                <p style="margin-top: 20px; color: #6B7280; font-size: 16px;">${message}</p>
            </div>
        `;
    }

    /**
     * 显示空状态
     * @param {string} containerId - 容器ID
     * @param {string} message - 空状态消息
     * @param {string} icon - 图标类名
     */
    static showEmptyState(containerId, message = '暂无数据', icon = 'fa-inbox') {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = `
            <div style="text-align: center; padding: 60px 20px;">
                <i class="fas ${icon}" style="font-size: 64px; color: #D1D5DB;"></i>
                <p style="margin-top: 20px; color: #6B7280; font-size: 16px;">${message}</p>
            </div>
        `;
    }
}

/**
 * 确认对话框
 */
class ConfirmDialog {
    /**
     * 显示确认对话框
     * @param {string} message - 确认消息
     * @param {function} onConfirm - 确认回调
     * @param {function} onCancel - 取消回调
     */
    static show(message, onConfirm, onCancel = null) {
        // 创建遮罩层
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
        `;

        // 创建对话框
        const dialog = document.createElement('div');
        dialog.style.cssText = `
            background: white;
            border-radius: 16px;
            padding: 32px;
            max-width: 400px;
            width: 90%;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
        `;

        dialog.innerHTML = `
            <div style="text-align: center;">
                <i class="fas fa-exclamation-circle" style="font-size: 48px; color: #F59E0B;"></i>
                <h3 style="margin-top: 16px; font-size: 18px; font-weight: 600;">确认操作</h3>
                <p style="margin-top: 12px; color: #6B7280; font-size: 14px;">${message}</p>
                <div style="margin-top: 24px; display: flex; gap: 12px;">
                    <button id="confirm-cancel" style="flex: 1; padding: 12px; border: 1px solid #E5E7EB; background: white; border-radius: 8px; cursor: pointer; font-size: 14px; font-weight: 500;">
                        取消
                    </button>
                    <button id="confirm-ok" style="flex: 1; padding: 12px; border: none; background: #EF4444; color: white; border-radius: 8px; cursor: pointer; font-size: 14px; font-weight: 500;">
                        确认
                    </button>
                </div>
            </div>
        `;

        overlay.appendChild(dialog);
        document.body.appendChild(overlay);

        // 绑定事件
        document.getElementById('confirm-ok').onclick = () => {
            document.body.removeChild(overlay);
            if (onConfirm) onConfirm();
        };

        document.getElementById('confirm-cancel').onclick = () => {
            document.body.removeChild(overlay);
            if (onCancel) onCancel();
        };

        // 点击遮罩层关闭
        overlay.onclick = (e) => {
            if (e.target === overlay) {
                document.body.removeChild(overlay);
                if (onCancel) onCancel();
            }
        };
    }
}

// 导出到全局
window.ValidationRules = ValidationRules;
window.FormValidator = FormValidator;
window.LoadingManager = LoadingManager;
window.ConfirmDialog = ConfirmDialog;
