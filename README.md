# 分布式AI管理平台 - NeuralFlow

一个端到端的人工智能模型生命周期管理平台，支持模型训练、部署和监控。

## 项目简介

NeuralFlow 是一个基于 FastAPI + SQLite 的分布式AI管理平台，提供：

- 🤖 **AI模型管理** - 创建、训练、部署AI模型
- 📊 **训练任务监控** - 实时查看训练进度和指标
- 🚀 **模型部署** - 一键部署模型为REST API服务
- 📈 **系统监控** - 实时监控系统资源和服务状态
- 🔄 **工作流设计** - 可视化低代码AI工作流编排

## 技术栈

### 后端
- **FastAPI** - 现代化的Python Web框架
- **SQLAlchemy** - ORM数据库操作
- **SQLite** - 轻量级数据库（无需额外安装）
- **Pydantic** - 数据验证
- **JWT** - 用户认证
- **Uvicorn** - ASGI服务器

### 前端
- **HTML/CSS/JavaScript** - 纯前端实现
- **Fetch API** - RESTful API调用
- **Font Awesome** - 图标库

## 项目结构

```
ai-platform-project1/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # 应用入口
│   │   ├── api.py          # API路由和逻辑
│   │   ├── models.py       # 数据库模型
│   │   └── database.py     # 数据库配置
│   ├── data/               # SQLite数据库文件
│   ├── .env                # 环境变量配置
│   ├── requirements.txt    # Python依赖
│   └── create_admin.py     # 创建管理员脚本
├── frontend/               # 前端代码
│   └── index.html          # 单页应用
├── .venv/                  # Python虚拟环境
└── README.md              # 本文档
```

## 快速开始

### 1. 环境要求

- Python 3.10+
- 现代浏览器（Chrome, Firefox, Edge等）

### 2. 安装依赖

```bash
# 激活虚拟环境（Windows）
.venv\Scripts\activate

# 或（Linux/Mac）
source .venv/bin/activate

# 安装Python依赖
pip install -r backend/requirements.txt
```

### 3. 创建管理员账户

```bash
cd backend
python create_admin.py
```

默认管理员账户：
- 用户名: `admin`
- 密码: `admin123`

### 4. 启动后端服务

```bash
cd backend
python -m app.main
```

后端将在 http://localhost:8000 启动

- API文档: http://localhost:8000/docs
- ReDoc文档: http://localhost:8000/redoc

### 5. 打开前端

在浏览器中打开 `frontend/index.html` 文件，或使用任何HTTP服务器：

```bash
# 使用Python内置服务器
cd frontend
python -m http.server 8080
```

然后访问 http://localhost:8080

## 功能说明

### 1. 用户认证

- 使用JWT token进行身份验证
- 登录后token自动存储在localStorage
- 支持登出功能

### 2. 系统仪表板

- 显示模型总数、训练任务数、部署数等统计信息
- 实时系统健康状态监控
- 快速操作入口

### 3. AI模型管理

**功能：**
- 创建新模型（支持PyTorch、TensorFlow等框架）
- 查看模型列表
- 删除模型
- 启动训练任务
- 部署模型

**支持的模型类型：**
- 图像分类 (classification)
- 目标检测 (detection)
- 图像分割 (segmentation)
- 自然语言处理 (nlp)

### 4. 训练任务管理

- 创建训练任务
- 实时查看训练进度
- 停止正在运行的任务
- 查看训练日志和指标
- 后台异步训练（模拟）

### 5. 部署管理

- 一键部署已训练模型
- 自动生成REST API端点
- 查看部署状态和健康检查
- 支持多实例部署
- 停止和删除部署

### 6. 工作流设计（演示功能）

- 可视化工作流编排
- 低代码AI流程设计
- 拖拽式组件布局

## API文档

后端提供完整的RESTful API：

### 认证
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户信息

### 模型管理
- `GET /api/models` - 获取模型列表
- `POST /api/models` - 创建新模型
- `GET /api/models/{id}` - 获取模型详情
- `PUT /api/models/{id}` - 更新模型
- `DELETE /api/models/{id}` - 删除模型

### 训练任务
- `GET /api/tasks` - 获取任务列表
- `GET /api/tasks/{id}` - 获取任务详情
- `POST /api/models/{id}/train` - 开始训练
- `POST /api/tasks/{id}/stop` - 停止任务
- `DELETE /api/tasks/{id}` - 删除任务

### 部署管理
- `GET /api/deployments` - 获取部署列表
- `GET /api/deployments/{id}` - 获取部署详情
- `POST /api/models/{id}/deploy` - 部署模型
- `POST /api/deployments/{id}/stop` - 停止部署
- `DELETE /api/deployments/{id}` - 删除部署

### 系统监控
- `GET /api/system/info` - 获取系统信息
- `GET /api/monitoring/metrics` - 获取监控指标

### 演示数据
- `POST /api/demo/create-sample-data` - 创建演示数据

## 配置说明

### 后端配置（.env）

```env
SECRET_KEY=your-super-secret-key-for-jwt
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=sqlite:///./data/ai_platform.db
```

### 前端配置

在 `frontend/index.html` 中修改API地址：

```javascript
const API_BASE_URL = 'http://localhost:8000';
```

## 数据库说明

系统使用SQLite数据库，无需额外安装数据库服务。数据库文件位于 `backend/data/ai_platform.db`。

### 数据库表结构

- **users** - 用户表
- **ai_models** - AI模型表
- **training_tasks** - 训练任务表
- **deployments** - 部署表
- **system_metrics** - 系统监控指标表

## 开发指南

### 添加新的API端点

1. 在 `backend/app/api.py` 中添加路由函数
2. 使用FastAPI装饰器定义路由
3. 添加Pydantic模型进行数据验证
4. 实现业务逻辑

示例：
```python
@app.get("/api/example")
async def example_endpoint(db: Session = Depends(get_db)):
    return {"message": "Hello World"}
```

### 修改数据库模型

1. 修改 `backend/app/models.py` 中的模型类
2. 删除 `backend/data/ai_platform.db`
3. 重新启动后端，数据库会自动重建

### 前端开发

前端是纯HTML/CSS/JavaScript实现，修改 `frontend/index.html` 即可。主要函数：

- `apiRequest()` - API请求封装
- `login()` - 登录逻辑
- `loadModels()` - 加载模型列表
- `loadTasks()` - 加载训练任务
- `loadDeployments()` - 加载部署列表

## 常见问题

### 1. 后端启动失败

检查Python版本和依赖是否正确安装：
```bash
python --version  # 需要3.10+
pip list
```

### 2. 登录失败

确保管理员账户已创建：
```bash
cd backend
python create_admin.py
```

### 3. 前端无法连接后端

- 检查后端是否运行在 http://localhost:8000
- 检查浏览器控制台的CORS错误
- 确认前端API_BASE_URL配置正确

### 4. 数据库错误

删除数据库文件并重新创建：
```bash
rm backend/data/ai_platform.db
python -m app.main
```

## 演示数据

系统提供演示数据生成功能：

1. 登录系统
2. 点击顶部的"演示数据"按钮
3. 系统将自动创建示例模型、训练任务和部署

演示数据包括：
- ResNet-50图像分类模型
- BERT文本情感分析模型
- YOLOv5目标检测模型
- 多个训练任务和部署实例

## 性能优化建议

1. **生产环境配置：**
   - 使用PostgreSQL或MySQL替代SQLite
   - 启用Redis缓存
   - 配置反向代理（Nginx）

2. **安全加固：**
   - 更改JWT密钥
   - 启用HTTPS
   - 配置CORS白名单
   - 使用环境变量管理敏感信息

3. **扩展性：**
   - 使用Celery处理后台任务
   - 部署多个Worker实例
   - 使用消息队列（RabbitMQ/Redis）

## 许可证

本项目为毕业设计演示系统，仅供学习和研究使用。

## 致谢

- 指导老师：张晋东 副教授
- 学院：吉林大学计算机科学与技术学院
- 研究室：机器视觉与智能控制研究室

## 联系方式

如有问题或建议，请联系开发团队。

---

**NeuralFlow** - 让AI开发更简单 🚀
