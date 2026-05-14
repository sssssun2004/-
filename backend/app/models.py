"""
数据库模型定义模块
定义了所有数据库表的ORM模型

包含的模型：
- User: 用户表
- AIModel: AI模型表
- TrainingTask: 训练任务表
- Deployment: 模型部署表
- SystemMetrics: 系统监控指标表
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from datetime import datetime


class User(Base):
    """
    用户表模型

    存储系统用户信息，包括认证信息和权限设置

    字段说明：
        id: 用户唯一标识
        username: 用户名（唯一，用于登录）
        email: 电子邮箱（唯一）
        hashed_password: 加密后的密码（使用pbkdf2_sha256）
        full_name: 用户全名
        is_active: 账户是否激活
        is_admin: 是否为管理员
        created_at: 账户创建时间
        updated_at: 最后更新时间

    关系：
        models: 用户创建的AI模型列表
        tasks: 用户创建的训练任务列表
        deployments: 用户创建的部署列表
    """
    __tablename__ = "users"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="用户ID")

    # 基本信息
    username = Column(String(50), unique=True, index=True, nullable=False, comment="用户名")
    email = Column(String(100), unique=True, index=True, comment="电子邮箱")
    hashed_password = Column(String(200), nullable=False, comment="加密密码")
    full_name = Column(String(100), comment="全名")

    # 权限控制
    is_active = Column(Boolean, default=True, comment="账户是否激活")
    is_admin = Column(Boolean, default=False, comment="是否为管理员")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系映射
    models = relationship("AIModel", back_populates="owner", cascade="all, delete-orphan")
    tasks = relationship("TrainingTask", back_populates="user", cascade="all, delete-orphan")
    deployments = relationship("Deployment", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', is_admin={self.is_admin})>"



class AIModel(Base):
    """
    AI模型表模型

    存储AI模型的元数据和训练结果

    字段说明：
        id: 模型唯一标识
        name: 模型名称
        description: 模型描述
        framework: 使用的深度学习框架（pytorch/tensorflow/onnx等）
        model_type: 模型类型（classification/detection/segmentation/nlp）
        status: 模型状态（draft/training/trained/deployed/failed）
        accuracy: 模型准确率（0-1之间的浮点数）
        loss: 训练损失值
        metrics: 其他评估指标（JSON格式）
        model_size: 模型文件大小（MB）
        model_path: 模型文件存储路径
        gpu_required: 是否需要GPU
        memory_required: 所需内存（GB）
        owner_id: 模型所有者ID（外键关联users表）
        is_public: 是否公开（其他用户是否可见）
        created_at: 创建时间
        updated_at: 最后更新时间
        trained_at: 训练完成时间

    关系：
        owner: 模型所有者（User对象）
        tasks: 关联的训练任务列表
        deployments: 关联的部署列表

    状态流转：
        draft -> training -> trained -> deployed
                    ↓
                  failed
    """
    __tablename__ = "ai_models"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="模型ID")

    # 基本信息
    name = Column(String(200), nullable=False, index=True, comment="模型名称")
    description = Column(Text, comment="模型描述")

    # 模型配置
    framework = Column(String(50), default="pytorch", comment="深度学习框架")
    model_type = Column(String(50), default="classification", comment="模型类型")

    # 状态信息
    status = Column(String(50), default="draft", comment="模型状态")

    # 训练结果
    accuracy = Column(Float, comment="模型准确率")
    loss = Column(Float, comment="训练损失")
    metrics = Column(JSON, comment="其他评估指标")

    # 存储信息
    model_size = Column(Float, comment="模型大小(MB)")
    model_path = Column(String(500), comment="模型文件路径")

    # 资源需求
    gpu_required = Column(Boolean, default=False, comment="是否需要GPU")
    memory_required = Column(Float, default=4.0, comment="所需内存(GB)")

    # 权限和归属
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="所有者ID")
    is_public = Column(Boolean, default=False, comment="是否公开")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    trained_at = Column(DateTime, comment="训练完成时间")

    # 关系映射
    owner = relationship("User", back_populates="models")
    tasks = relationship("TrainingTask", back_populates="model", cascade="all, delete-orphan")
    deployments = relationship("Deployment", back_populates="model", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AIModel(id={self.id}, name='{self.name}', status='{self.status}', framework='{self.framework}')>"



class TrainingTask(Base):
    """
    训练任务表模型

    存储模型训练任务的配置和执行状态

    字段说明：
        id: 任务唯一标识
        task_id: 任务业务ID（格式：TR-YYYYMMDD-XXXXXXXX）
        name: 任务名称
        model_id: 关联的模型ID（外键）
        user_id: 创建任务的用户ID（外键）
        config: 训练配置（JSON格式）
        hyperparameters: 超参数配置（JSON格式）
        status: 任务状态（pending/running/paused/completed/failed）
        progress: 训练进度（0-100）
        current_epoch: 当前训练轮次
        total_epochs: 总训练轮次
        gpu_count: 使用的GPU数量
        cpu_count: 使用的CPU核心数
        memory_gb: 使用的内存（GB）
        log_path: 训练日志文件路径
        output_path: 输出文件路径
        started_at: 任务开始时间
        completed_at: 任务完成时间
        estimated_completion: 预计完成时间
        created_at: 任务创建时间
        updated_at: 最后更新时间

    关系：
        model: 关联的AI模型对象
        user: 创建任务的用户对象

    状态流转：
        pending -> running -> completed
                     ↓
                   paused -> running
                     ↓
                   failed
    """
    __tablename__ = "training_tasks"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="任务ID")

    # 业务标识
    task_id = Column(String(100), unique=True, index=True, nullable=False, comment="任务业务ID")
    name = Column(String(200), nullable=False, comment="任务名称")

    # 关联信息
    model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=False, comment="模型ID")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")

    # 训练配置
    config = Column(JSON, comment="训练配置")
    hyperparameters = Column(JSON, comment="超参数配置")

    # 状态信息
    status = Column(String(50), default="pending", comment="任务状态")
    progress = Column(Float, default=0.0, comment="训练进度(0-100)")
    current_epoch = Column(Integer, default=0, comment="当前轮次")
    total_epochs = Column(Integer, default=10, comment="总轮次")

    # 资源配置
    gpu_count = Column(Integer, default=0, comment="GPU数量")
    cpu_count = Column(Integer, default=2, comment="CPU核心数")
    memory_gb = Column(Float, default=8.0, comment="内存大小(GB)")

    # 日志和输出
    log_path = Column(String(500), comment="日志文件路径")
    output_path = Column(String(500), comment="输出文件路径")

    # 时间信息
    started_at = Column(DateTime, comment="开始时间")
    completed_at = Column(DateTime, comment="完成时间")
    estimated_completion = Column(DateTime, comment="预计完成时间")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系映射
    model = relationship("AIModel", back_populates="tasks")
    user = relationship("User", back_populates="tasks")

    def __repr__(self):
        return f"<TrainingTask(id={self.id}, task_id='{self.task_id}', status='{self.status}', progress={self.progress}%)>"



class Deployment(Base):
    """
    模型部署表模型

    存储模型部署的配置和运行状态

    字段说明：
        id: 部署唯一标识
        deployment_id: 部署业务ID（格式：DEP-YYYYMMDD-XXXXXXXX）
        name: 部署名称
        model_id: 关联的模型ID（外键）
        user_id: 创建部署的用户ID（外键）
        endpoint: 部署的API端点URL
        port: 服务端口号
        replicas: 副本数量（用于负载均衡）
        cpu_limit: CPU资源限制（如：1000m = 1核）
        memory_limit: 内存资源限制（如：2Gi = 2GB）
        gpu_limit: GPU资源限制
        status: 部署状态（pending/deploying/running/stopped/failed）
        health_status: 健康状态（healthy/unhealthy/unknown）
        auto_scaling: 是否启用自动伸缩
        min_replicas: 最小副本数
        max_replicas: 最大副本数
        request_count: 请求总数
        avg_response_time: 平均响应时间（毫秒）
        error_rate: 错误率（0-1）
        created_at: 创建时间
        updated_at: 最后更新时间
        deployed_at: 部署完成时间

    关系：
        model: 关联的AI模型对象
        user: 创建部署的用户对象

    状态流转：
        pending -> deploying -> running -> stopped
                      ↓
                    failed
    """
    __tablename__ = "deployments"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="部署ID")

    # 业务标识
    deployment_id = Column(String(100), unique=True, index=True, nullable=False, comment="部署业务ID")
    name = Column(String(200), nullable=False, comment="部署名称")

    # 关联信息
    model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=False, comment="模型ID")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")

    # 部署配置
    endpoint = Column(String(500), comment="API端点URL")
    port = Column(Integer, default=8000, comment="服务端口")
    replicas = Column(Integer, default=1, comment="副本数量")

    # 资源限制（Kubernetes风格）
    cpu_limit = Column(String(50), default="1000m", comment="CPU限制")
    memory_limit = Column(String(50), default="2Gi", comment="内存限制")
    gpu_limit = Column(String(50), comment="GPU限制")

    # 状态信息
    status = Column(String(50), default="pending", comment="部署状态")
    health_status = Column(String(50), default="unknown", comment="健康状态")

    # 自动伸缩配置
    auto_scaling = Column(Boolean, default=False, comment="是否启用自动伸缩")
    min_replicas = Column(Integer, default=1, comment="最小副本数")
    max_replicas = Column(Integer, default=10, comment="最大副本数")

    # 监控指标
    request_count = Column(Integer, default=0, comment="请求总数")
    avg_response_time = Column(Float, default=0.0, comment="平均响应时间(ms)")
    error_rate = Column(Float, default=0.0, comment="错误率")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    deployed_at = Column(DateTime, comment="部署完成时间")

    # 关系映射
    model = relationship("AIModel", back_populates="deployments")
    user = relationship("User", back_populates="deployments")

    def __repr__(self):
        return f"<Deployment(id={self.id}, deployment_id='{self.deployment_id}', status='{self.status}', endpoint='{self.endpoint}')>"



class SystemMetrics(Base):
    """
    系统监控指标表模型

    存储系统资源使用情况的时序数据

    字段说明：
        id: 记录唯一标识
        timestamp: 记录时间戳
        cpu_usage: CPU使用率（百分比，0-100）
        gpu_usage: GPU使用率（百分比，0-100）
        memory_usage: 内存使用率（百分比，0-100）
        disk_usage: 磁盘使用率（百分比，0-100）
        network_in: 网络入站流量（MB/s）
        network_out: 网络出站流量（MB/s）
        active_tasks: 活跃任务数
        queued_tasks: 排队任务数
        active_deployments: 活跃部署数

    用途：
        - 系统性能监控
        - 资源使用趋势分析
        - 容量规划
        - 告警触发

    注意：
        - 建议定期清理历史数据，避免表过大
        - 可以按时间范围查询进行聚合分析
    """
    __tablename__ = "system_metrics"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="记录ID")

    # 时间戳（建立索引以加速时间范围查询）
    timestamp = Column(DateTime, default=datetime.utcnow, index=True, comment="记录时间")

    # 资源使用率（百分比）
    cpu_usage = Column(Float, comment="CPU使用率(%)")
    gpu_usage = Column(Float, comment="GPU使用率(%)")
    memory_usage = Column(Float, comment="内存使用率(%)")
    disk_usage = Column(Float, comment="磁盘使用率(%)")

    # 网络流量（MB/s）
    network_in = Column(Float, comment="网络入站流量(MB/s)")
    network_out = Column(Float, comment="网络出站流量(MB/s)")

    # 任务统计
    active_tasks = Column(Integer, comment="活跃任务数")
    queued_tasks = Column(Integer, comment="排队任务数")

    # 部署统计
    active_deployments = Column(Integer, comment="活跃部署数")

    def __repr__(self):
        return f"<SystemMetrics(timestamp='{self.timestamp}', cpu={self.cpu_usage}%, memory={self.memory_usage}%)>"


class Workflow(Base):
    """
    工作流表模型

    存储用户创建的AI工作流定义

    字段说明：
        id: 工作流唯一标识
        workflow_id: 工作流业务ID（格式：WF-YYYYMMDD-XXXXXXXX）
        name: 工作流名称
        description: 工作流描述
        user_id: 创建者ID（外键）
        definition: 工作流定义（JSON格式，包含节点和连接）
        status: 工作流状态（draft/active/archived）
        version: 版本号
        is_public: 是否公开
        execution_count: 执行次数
        last_executed_at: 最后执行时间
        created_at: 创建时间
        updated_at: 更新时间

    关系：
        user: 创建者（User对象）
        executions: 执行记录列表

    工作流定义格式（definition字段）：
        {
            "nodes": [
                {
                    "id": "node_1",
                    "type": "data_input",
                    "label": "数据输入",
                    "position": {"x": 100, "y": 100},
                    "config": {...}
                },
                {
                    "id": "node_2",
                    "type": "ai_model",
                    "label": "AI模型",
                    "position": {"x": 300, "y": 100},
                    "config": {"model_id": 1}
                }
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source": "node_1",
                    "target": "node_2"
                }
            ]
        }
    """
    __tablename__ = "workflows"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="工作流ID")

    # 业务标识
    workflow_id = Column(String(100), unique=True, index=True, nullable=False, comment="工作流业务ID")
    name = Column(String(200), nullable=False, comment="工作流名称")
    description = Column(Text, comment="工作流描述")

    # 关联信息
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="创建者ID")

    # 工作流定义（JSON格式）
    definition = Column(JSON, nullable=False, comment="工作流定义")

    # 状态信息
    status = Column(String(50), default="draft", comment="工作流状态")
    version = Column(Integer, default=1, comment="版本号")
    is_public = Column(Boolean, default=False, comment="是否公开")

    # 统计信息
    execution_count = Column(Integer, default=0, comment="执行次数")
    last_executed_at = Column(DateTime, comment="最后执行时间")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系映射
    user = relationship("User", backref="workflows")
    executions = relationship("WorkflowExecution", back_populates="workflow", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Workflow(id={self.id}, workflow_id='{self.workflow_id}', name='{self.name}', status='{self.status}')>"


class WorkflowExecution(Base):
    """
    工作流执行记录表模型

    存储工作流的执行历史和状态

    字段说明：
        id: 执行记录唯一标识
        execution_id: 执行业务ID（格式：EXE-YYYYMMDD-XXXXXXXX）
        workflow_id: 关联的工作流ID（外键）
        user_id: 执行者ID（外键）
        status: 执行状态（pending/running/completed/failed/cancelled）
        progress: 执行进度（0-100）
        current_node: 当前执行的节点ID
        input_data: 输入数据（JSON格式）
        output_data: 输出数据（JSON格式）
        error_message: 错误信息
        execution_log: 执行日志（JSON格式）
        started_at: 开始时间
        completed_at: 完成时间
        duration: 执行时长（秒）
        created_at: 创建时间

    关系：
        workflow: 关联的工作流（Workflow对象）
        user: 执行者（User对象）

    状态流转：
        pending -> running -> completed
                     ↓
                   failed
                     ↓
                 cancelled

    执行日志格式（execution_log字段）：
        [
            {
                "timestamp": "2024-02-02T10:00:00",
                "node_id": "node_1",
                "action": "start",
                "message": "开始执行数据输入节点"
            },
            {
                "timestamp": "2024-02-02T10:00:05",
                "node_id": "node_1",
                "action": "complete",
                "message": "数据输入完成"
            }
        ]
    """
    __tablename__ = "workflow_executions"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="执行记录ID")

    # 业务标识
    execution_id = Column(String(100), unique=True, index=True, nullable=False, comment="执行业务ID")

    # 关联信息
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=False, comment="工作流ID")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="执行者ID")

    # 执行状态
    status = Column(String(50), default="pending", comment="执行状态")
    progress = Column(Float, default=0.0, comment="执行进度(0-100)")
    current_node = Column(String(100), comment="当前节点ID")

    # 数据
    input_data = Column(JSON, comment="输入数据")
    output_data = Column(JSON, comment="输出数据")
    error_message = Column(Text, comment="错误信息")
    execution_log = Column(JSON, comment="执行日志")

    # 时间信息
    started_at = Column(DateTime, comment="开始时间")
    completed_at = Column(DateTime, comment="完成时间")
    duration = Column(Float, comment="执行时长(秒)")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")

    # 关系映射
    workflow = relationship("Workflow", back_populates="executions")
    user = relationship("User", backref="workflow_executions")

    def __repr__(self):
        return f"<WorkflowExecution(id={self.id}, execution_id='{self.execution_id}', status='{self.status}', progress={self.progress}%)>"

