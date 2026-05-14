# 前端表单验证使用说明

## 概述

`validation.js` 提供了一套完整的前端表单验证工具，包括：
- 表单字段验证
- 加载状态管理
- 确认对话框
- 错误提示显示

## 引入方式

在 `index.html` 的 `<head>` 部分添加：

```html
<script src="validation.js"></script>
```

## 1. 表单验证 (FormValidator)

### 1.1 验证单个字段

```javascript
// 验证模型名称
const result = FormValidator.validateField(
    document.getElementById('modelName').value,
    ValidationRules.modelName
);

if (!result.valid) {
    FormValidator.showFieldError('modelName', result.message);
} else {
    FormValidator.clearFieldError('modelName');
}
```

### 1.2 验证整个表单

```javascript
// 创建模型表单验证示例
function validateCreateModelForm() {
    const formData = {
        name: document.getElementById('modelName').value,
        framework: document.getElementById('framework').value,
        model_type: document.getElementById('modelType').value
    };

    const rules = {
        name: ValidationRules.modelName,
        framework: ValidationRules.framework,
        model_type: ValidationRules.modelType
    };

    const { valid, errors } = FormValidator.validateForm(formData, rules);

    if (!valid) {
        // 显示所有错误
        FormValidator.showFormErrors({
            modelName: errors.name,
            framework: errors.framework,
            modelType: errors.model_type
        });
        return false;
    }

    return true;
}
```

### 1.3 清除错误提示

```javascript
// 清除单个字段错误
FormValidator.clearFieldError('modelName');

// 清除多个字段错误
FormValidator.clearAllErrors(['modelName', 'framework', 'modelType']);
```

## 2. 加载状态管理 (LoadingManager)

### 2.1 按钮加载状态

```javascript
// 显示加载状态
LoadingManager.showButtonLoading('createModelBtn', '创建中...');

// 执行异步操作
try {
    await createModel(modelData);
    showNotification('模型创建成功', 'success');
} catch (error) {
    showNotification('创建失败: ' + error.message, 'error');
} finally {
    // 隐藏加载状态
    LoadingManager.hideButtonLoading('createModelBtn');
}
```

### 2.2 页面加载状态

```javascript
// 显示加载中
LoadingManager.showPageLoading('modelsContainer', '加载模型列表...');

// 加载数据
const models = await fetchModels();

// 显示数据或空状态
if (models.length === 0) {
    LoadingManager.showEmptyState('modelsContainer', '暂无模型', 'fa-cube');
} else {
    renderModels(models);
}
```

## 3. 确认对话框 (ConfirmDialog)

```javascript
// 删除确认
ConfirmDialog.show(
    '确定要删除这个模型吗？此操作不可撤销。',
    async () => {
        // 确认回调
        try {
            await deleteModel(modelId);
            showNotification('删除成功', 'success');
            loadModels();
        } catch (error) {
            showNotification('删除失败: ' + error.message, 'error');
        }
    },
    () => {
        // 取消回调（可选）
        console.log('用户取消了删除操作');
    }
);
```

## 4. 完整示例：创建模型表单

```javascript
async function handleCreateModel() {
    // 1. 清除之前的错误
    FormValidator.clearAllErrors(['modelName', 'modelDescription', 'framework', 'modelType']);

    // 2. 获取表单数据
    const formData = {
        name: document.getElementById('modelName').value,
        description: document.getElementById('modelDescription').value,
        framework: document.getElementById('framework').value,
        model_type: document.getElementById('modelType').value,
        gpu_required: document.getElementById('gpuRequired').checked
    };

    // 3. 验证表单
    const rules = {
        name: ValidationRules.modelName,
        framework: ValidationRules.framework,
        model_type: ValidationRules.modelType
    };

    const { valid, errors } = FormValidator.validateForm(formData, rules);

    if (!valid) {
        FormValidator.showFormErrors({
            modelName: errors.name,
            framework: errors.framework,
            modelType: errors.model_type
        });
        return;
    }

    // 4. 显示加载状态
    LoadingManager.showButtonLoading('createModelBtn', '创建中...');

    try {
        // 5. 发送请求
        const response = await fetch(`${API_BASE_URL}/api/models`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${getToken()}`
            },
            body: JSON.stringify(formData)
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '创建失败');
        }

        // 6. 成功处理
        showNotification('模型创建成功！', 'success');
        closeModal('createModelModal');
        loadModels(); // 刷新列表

    } catch (error) {
        // 7. 错误处理
        showNotification('创建失败: ' + error.message, 'error');
    } finally {
        // 8. 隐藏加载状态
        LoadingManager.hideButtonLoading('createModelBtn');
    }
}
```

## 5. 完整示例：创建训练任务表单

```javascript
async function handleCreateTrainingTask() {
    // 清除错误
    FormValidator.clearAllErrors(['taskName', 'modelSelect', 'totalEpochs', 'gpuCount', 'batchSize', 'learningRate']);

    // 获取表单数据
    const formData = {
        name: document.getElementById('taskName').value,
        model_id: parseInt(document.getElementById('modelSelect').value),
        total_epochs: parseInt(document.getElementById('totalEpochs').value),
        gpu_count: parseInt(document.getElementById('gpuCount').value) || 0,
        config: {
            batch_size: parseInt(document.getElementById('batchSize').value) || 32,
            learning_rate: parseFloat(document.getElementById('learningRate').value) || 0.001
        }
    };

    // 验证表单
    const rules = {
        name: ValidationRules.taskName,
        model_id: { required: true, type: 'number', message: '请选择模型' },
        total_epochs: ValidationRules.epochs,
        gpu_count: ValidationRules.gpuCount
    };

    const { valid, errors } = FormValidator.validateForm(formData, rules);

    if (!valid) {
        FormValidator.showFormErrors({
            taskName: errors.name,
            modelSelect: errors.model_id,
            totalEpochs: errors.total_epochs,
            gpuCount: errors.gpu_count
        });
        return;
    }

    // 验证配置参数
    if (formData.config.batch_size) {
        const batchSizeResult = FormValidator.validateField(
            formData.config.batch_size,
            ValidationRules.batchSize
        );
        if (!batchSizeResult.valid) {
            FormValidator.showFieldError('batchSize', batchSizeResult.message);
            return;
        }
    }

    if (formData.config.learning_rate) {
        const lrResult = FormValidator.validateField(
            formData.config.learning_rate,
            ValidationRules.learningRate
        );
        if (!lrResult.valid) {
            FormValidator.showFieldError('learningRate', lrResult.message);
            return;
        }
    }

    // 显示加载状态
    LoadingManager.showButtonLoading('createTaskBtn', '创建中...');

    try {
        const response = await fetch(`${API_BASE_URL}/api/tasks`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${getToken()}`
            },
            body: JSON.stringify(formData)
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '创建失败');
        }

        showNotification('训练任务创建成功！', 'success');
        closeModal('createTaskModal');
        loadTasks();

    } catch (error) {
        showNotification('创建失败: ' + error.message, 'error');
    } finally {
        LoadingManager.hideButtonLoading('createTaskBtn');
    }
}
```

## 6. 实时验证示例

```javascript
// 为输入框添加实时验证
document.getElementById('modelName').addEventListener('input', function() {
    const result = FormValidator.validateField(this.value, ValidationRules.modelName);
    if (!result.valid) {
        FormValidator.showFieldError('modelName', result.message);
    } else {
        FormValidator.clearFieldError('modelName');
    }
});

document.getElementById('totalEpochs').addEventListener('input', function() {
    const result = FormValidator.validateField(this.value, ValidationRules.epochs);
    if (!result.valid) {
        FormValidator.showFieldError('totalEpochs', result.message);
    } else {
        FormValidator.clearFieldError('totalEpochs');
    }
});
```

## 7. 自定义验证规则

```javascript
// 添加自定义验证规则
const customRules = {
    email: {
        required: true,
        pattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
        message: '请输入有效的电子邮箱地址'
    },
    password: {
        required: true,
        minLength: 8,
        pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/,
        message: '密码必须至少8位，包含大小写字母和数字'
    }
};

// 使用自定义规则
const result = FormValidator.validateField(
    document.getElementById('email').value,
    customRules.email
);
```

## 8. CSS样式建议

在你的CSS中添加以下样式以支持错误显示：

```css
/* 错误状态的输入框 */
input.error,
select.error,
textarea.error {
    border-color: #EF4444 !important;
    box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
}

/* 错误提示文本 */
.field-error {
    color: #EF4444;
    font-size: 12px;
    margin-top: 4px;
    display: flex;
    align-items: center;
    gap: 4px;
}

.field-error::before {
    content: '⚠';
}

/* 加载按钮样式 */
button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

button .fa-spinner {
    animation: spin 1s linear infinite;
}

@keyframes spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}
```

## 9. 最佳实践

1. **总是在提交前验证**
   - 在发送API请求前进行客户端验证
   - 减少不必要的网络请求

2. **提供即时反馈**
   - 使用实时验证给用户即时反馈
   - 在用户输入时显示错误提示

3. **清晰的错误消息**
   - 使用具体的错误消息
   - 告诉用户如何修正错误

4. **加载状态指示**
   - 在异步操作时显示加载状态
   - 防止用户重复提交

5. **确认重要操作**
   - 对删除等危险操作使用确认对话框
   - 给用户撤销的机会

## 10. 故障排除

### 问题：验证不生效
- 检查是否正确引入了 `validation.js`
- 检查字段ID是否正确
- 检查验证规则是否正确配置

### 问题：错误提示不显示
- 检查CSS样式是否正确加载
- 检查字段的父元素是否存在
- 检查控制台是否有JavaScript错误

### 问题：加载状态不消失
- 确保在 `finally` 块中调用 `hideButtonLoading`
- 检查是否有未捕获的异常

## 总结

使用这套验证工具可以：
- ✅ 提升用户体验
- ✅ 减少无效请求
- ✅ 提供清晰的错误反馈
- ✅ 统一的验证逻辑
- ✅ 易于维护和扩展
