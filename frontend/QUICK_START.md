# 如何使用前端表单验证

## 快速开始

### 1. 在HTML中引入验证模块

在 `index.html` 的 `<head>` 部分，在其他脚本之前添加：

```html
<script src="validation.js"></script>
```

### 2. 为创建模型表单添加验证

找到创建模型的函数，修改为：

```javascript
async function createModel() {
    // 清除之前的错误
    FormValidator.clearAllErrors(['modelName', 'modelDescription', 'framework', 'modelType']);

    // 获取表单数据
    const formData = {
        name: document.getElementById('modelName').value,
        description: document.getElementById('modelDescription').value,
        framework: document.getElementById('framework').value,
        model_type: document.getElementById('modelType').value,
        gpu_required: document.getElementById('gpuRequired').checked
    };

    // 验证表单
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

    // 显示加载状态
    LoadingManager.showButtonLoading('createModelBtn', '创建中...');

    try {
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

        showNotification('模型创建成功！', 'success');
        closeModal('createModelModal');
        loadModels();

    } catch (error) {
        showNotification('创建失败: ' + error.message, 'error');
    } finally {
        LoadingManager.hideButtonLoading('createModelBtn');
    }
}
```

### 3. 为删除操作添加确认对话框

找到删除模型的函数，修改为：

```javascript
async function deleteModel(modelId) {
    ConfirmDialog.show(
        '确定要删除这个模型吗？此操作不可撤销。',
        async () => {
            try {
                const response = await fetch(`${API_BASE_URL}/api/models/${modelId}`, {
                    method: 'DELETE',
                    headers: {
                        'Authorization': `Bearer ${getToken()}`
                    }
                });

                if (!response.ok) {
                    throw new Error('删除失败');
                }

                showNotification('删除成功', 'success');
                loadModels();

            } catch (error) {
                showNotification('删除失败: ' + error.message, 'error');
            }
        }
    );
}
```

### 4. 添加CSS样式

在 `<style>` 标签中添加：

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
```

## 完整示例

查看 `frontend/VALIDATION_GUIDE.md` 获取更多示例和详细说明。

## 可用的验证规则

- `ValidationRules.modelName` - 模型名称（1-200字符）
- `ValidationRules.framework` - 框架类型
- `ValidationRules.modelType` - 模型类型
- `ValidationRules.taskName` - 任务名称
- `ValidationRules.epochs` - 训练轮次（1-1000）
- `ValidationRules.gpuCount` - GPU数量（0-8）
- `ValidationRules.batchSize` - 批次大小（1-1024）
- `ValidationRules.learningRate` - 学习率（0.000001-1.0）
- `ValidationRules.deploymentName` - 部署名称
- `ValidationRules.replicas` - 副本数量（1-10）
- `ValidationRules.port` - 端口号（1024-65535）

## 工具类

- `FormValidator` - 表单验证
- `LoadingManager` - 加载状态管理
- `ConfirmDialog` - 确认对话框

## 更多信息

详细的使用指南请查看：`frontend/VALIDATION_GUIDE.md`
