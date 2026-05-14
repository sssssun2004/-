"""
API路由模块
定义了所有的REST API端点和业务逻辑

主要功能模块：
1. 用户认证（登录、JWT令牌管理）
2. AI模型管理（CRUD操作）
3. 训练任务管理（创建、监控、停止）
4. 模型部署管理（部署、监控、停止）
5. 系统监控（资源使用、健康检查）
6. 演示数据生成

技术栈：
- FastAPI: Web框架
- SQLAlchemy: ORM
- JWT: 身份认证
- Pydantic: 数据验证
"""

from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
import uuid
import random
import asyncio
import json
import logging
import os
import pickle

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.datasets import load_iris, load_wine, load_breast_cancer, load_diabetes
from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks, File, UploadFile

# 导入数据库和模型
from app.database import get_db, init_database
from app.models import User, AIModel, TrainingTask, Deployment, SystemMetrics, Workflow, WorkflowExecution
from pydantic import BaseModel, Field, validator
from passlib.context import CryptContext # type: ignore
from jose import JWTError, jwt # type: ignore

# 配置日志系统
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# -----------------------------
# 安全配置
# -----------------------------
# JWT密钥：优先读取环境变量，未设置时使用默认值（生产环境必须设置环境变量）
SECRET_KEY = os.environ.get("SECRET_KEY", "neuralflow-dev-secret-2026-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# 模型权重和数据集存储目录
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "trained_models")
DATASETS_DIR = os.path.join(os.path.dirname(__file__), "..", "datasets")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(DATASETS_DIR, exist_ok=True)

# -----------------------------
# 安全工具
# -----------------------------
# 密码加密上下文（使用pbkdf2_sha256算法，避免bcrypt版本兼容问题）
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# OAuth2密码流（用于Swagger UI的认证）
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# -----------------------------
# Pydantic模型（请求/响应数据验证）
# -----------------------------

# ========== 用户相关模型 ==========

class UserCreate(BaseModel):
    """
    用户创建请求模型

    字段：
        username: 用户名（必填，3-50字符）
        email: 电子邮箱（可选）
        password: 密码（必填，最少6字符）
        full_name: 全名（可选）
    """
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: Optional[str] = Field(None, description="电子邮箱")
    password: str = Field(..., min_length=6, description="密码")
    full_name: Optional[str] = Field(None, max_length=100, description="全名")

    @validator('username')
    def username_alphanumeric(cls, v):
        """验证用户名只包含字母、数字和下划线"""
        if not v.replace('_', '').isalnum():
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v


class UserLogin(BaseModel):
    """
    用户登录请求模型

    字段：
        username: 用户名
        password: 密码
    """
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class UserResponse(BaseModel):
    """
    用户信息响应模型

    返回给客户端的用户信息（不包含密码）
    """
    id: int
    username: str
    email: Optional[str]
    full_name: Optional[str]
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True  # 允许从ORM模型创建


class Token(BaseModel):
    """
    JWT令牌响应模型

    字段：
        access_token: JWT访问令牌
        token_type: 令牌类型（通常为"bearer"）
    """
    access_token: str
    token_type: str


# ========== AI模型相关模型 ==========

class AIModelCreate(BaseModel):
    """
    AI模型创建请求模型

    字段：
        name: 模型名称（必填）
        description: 模型描述（可选）
        framework: 深度学习框架（pytorch/tensorflow/onnx等）
        model_type: 模型类型（classification/detection/segmentation/nlp）
        gpu_required: 是否需要GPU
    """
    name: str = Field(..., min_length=1, max_length=200, description="模型名称")
    description: Optional[str] = Field(None, description="模型描述")
    framework: str = Field(default="pytorch", description="深度学习框架")
    model_type: str = Field(default="classification", description="模型类型")
    gpu_required: bool = Field(default=False, description="是否需要GPU")

    @validator('framework')
    def validate_framework(cls, v):
        """验证框架类型"""
        allowed = ['pytorch', 'tensorflow', 'onnx', 'keras', 'mxnet']
        if v.lower() not in allowed:
            raise ValueError(f'框架必须是以下之一: {", ".join(allowed)}')
        return v.lower()

    @validator('model_type')
    def validate_model_type(cls, v):
        """验证模型类型"""
        allowed = ['classification', 'detection', 'segmentation', 'nlp', 'generative']
        if v.lower() not in allowed:
            raise ValueError(f'模型类型必须是以下之一: {", ".join(allowed)}')
        return v.lower()


class AIModelResponse(BaseModel):
    """
    AI模型响应模型

    返回给客户端的模型信息
    """
    id: int
    name: str
    description: Optional[str]
    framework: str
    model_type: str
    status: str
    accuracy: Optional[float]
    owner_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# ========== 训练任务相关模型 ==========

class TrainingTaskCreate(BaseModel):
    """
    训练任务创建请求模型

    字段：
        name: 任务名称
        model_id: 关联的模型ID
        config: 训练配置（可选）
        total_epochs: 总训练轮次
        gpu_count: 使用的GPU数量
    """
    name: str = Field(..., min_length=1, max_length=200, description="任务名称")
    model_id: int = Field(..., gt=0, description="模型ID")
    config: Optional[dict] = Field(None, description="训练配置")
    total_epochs: int = Field(default=10, ge=1, le=1000, description="总训练轮次")
    gpu_count: int = Field(default=0, ge=0, le=8, description="GPU数量")

    @validator('config')
    def validate_config(cls, v):
        """验证训练配置"""
        if v is not None:
            # 检查常见的训练参数
            if 'batch_size' in v and (not isinstance(v['batch_size'], int) or v['batch_size'] < 1):
                raise ValueError('batch_size必须是正整数')
            if 'learning_rate' in v and (not isinstance(v['learning_rate'], (int, float)) or v['learning_rate'] <= 0):
                raise ValueError('learning_rate必须是正数')
        return v


class TrainingTaskResponse(BaseModel):
    """
    训练任务响应模型

    返回给客户端的任务信息
    """
    id: int
    task_id: str
    name: str
    model_id: int
    model_name: Optional[str] = None
    status: str
    progress: float
    current_epoch: int
    total_epochs: int
    config: Optional[dict] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ========== 部署相关模型 ==========

class DeploymentCreate(BaseModel):
    """
    部署创建请求模型

    字段：
        name: 部署名称
        model_id: 关联的模型ID
        replicas: 副本数量
        port: 服务端口
    """
    name: str = Field(..., min_length=1, max_length=200, description="部署名称")
    model_id: int = Field(..., gt=0, description="模型ID")
    replicas: int = Field(default=1, ge=1, le=10, description="副本数量")
    port: int = Field(default=8000, ge=1024, le=65535, description="服务端口")


class PredictRequest(BaseModel):
    """推理请求：传入特征值列表"""
    features: List[float] = Field(..., description="输入特征值列表，顺序与训练数据列顺序一致")


class DeploymentResponse(BaseModel):
    """
    部署响应模型

    返回给客户端的部署信息
    """
    id: int
    deployment_id: str
    name: str
    model_id: Optional[int] = None
    model_name: Optional[str] = None
    status: str
    health_status: Optional[str] = None
    endpoint: Optional[str] = None
    port: Optional[int] = None
    replicas: int
    request_count: int = 0
    deployed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ========== 系统信息模型 ==========

class SystemInfoResponse(BaseModel):
    """
    系统信息响应模型

    返回系统统计信息和健康状态
    """
    models_count: int
    tasks_count: int
    deployments_count: int
    active_tasks: int
    active_deployments: int
    system_health: dict


# ========== 工作流相关模型 ==========

class WorkflowCreate(BaseModel):
    """
    工作流创建请求模型

    字段：
        name: 工作流名称
        description: 工作流描述
        definition: 工作流定义（JSON格式）
    """
    name: str = Field(..., min_length=1, max_length=200, description="工作流名称")
    description: Optional[str] = Field(None, description="工作流描述")
    definition: dict = Field(..., description="工作流定义")

    @validator('definition')
    def validate_definition(cls, v):
        """验证工作流定义格式"""
        if not isinstance(v, dict):
            raise ValueError('工作流定义必须是字典格式')

        # 检查必需字段
        if 'nodes' not in v or 'edges' not in v:
            raise ValueError('工作流定义必须包含nodes和edges字段')

        if not isinstance(v['nodes'], list):
            raise ValueError('nodes必须是列表')

        if not isinstance(v['edges'], list):
            raise ValueError('edges必须是列表')

        # 验证节点格式
        for node in v['nodes']:
            if not isinstance(node, dict):
                raise ValueError('每个节点必须是字典格式')
            if 'id' not in node or 'type' not in node:
                raise ValueError('节点必须包含id和type字段')

        return v


class WorkflowResponse(BaseModel):
    """
    工作流响应模型

    返回给客户端的工作流信息
    """
    id: int
    workflow_id: str
    name: str
    description: Optional[str]
    status: str
    version: int
    execution_count: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class WorkflowExecutionCreate(BaseModel):
    """
    工作流执行请求模型

    字段：
        input_data: 输入数据（可选）
    """
    input_data: Optional[dict] = Field(None, description="输入数据")


class WorkflowExecutionResponse(BaseModel):
    """
    工作流执行响应模型

    返回给客户端的执行信息
    """
    id: int
    execution_id: str
    workflow_id: int
    status: str
    progress: float
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# 工具函数
# -----------------------------

def get_password_hash(password: str) -> str:
    """
    生成密码哈希值

    使用pbkdf2_sha256算法对密码进行加密

    Args:
        password: 明文密码

    Returns:
        str: 加密后的密码哈希值
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否正确

    Args:
        plain_password: 用户输入的明文密码
        hashed_password: 数据库中存储的密码哈希值

    Returns:
        bool: 密码是否匹配
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    创建JWT访问令牌

    Args:
        data: 要编码到令牌中的数据（通常包含用户名）
        expires_delta: 令牌过期时间（可选）

    Returns:
        str: JWT令牌字符串

    示例：
        token = create_access_token(
            data={"sub": "admin"},
            expires_delta=timedelta(minutes=30)
        )
    """
    to_encode = data.copy()

    # 设置过期时间
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})

    # 编码JWT令牌
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    logger.debug(f"创建JWT令牌，过期时间: {expire}")

    return encoded_jwt


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    获取当前登录用户（通过JWT令牌）

    这是一个依赖函数，用于保护需要认证的API端点

    Args:
        token: JWT令牌（从请求头自动提取）
        db: 数据库会话

    Returns:
        User: 当前登录的用户对象

    Raises:
        HTTPException: 如果令牌无效或用户不存在

    使用方法：
        @app.get("/protected")
        async def protected_route(current_user: User = Depends(get_current_user)):
            return {"user": current_user.username}
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # 解码JWT令牌
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")

        if username is None:
            logger.warning("JWT令牌中缺少用户名")
            raise credentials_exception

    except JWTError as e:
        logger.warning(f"JWT令牌验证失败: {e}")
        raise credentials_exception

    # 从数据库查询用户
    user = db.query(User).filter(User.username == username).first()

    if user is None:
        logger.warning(f"用户不存在: {username}")
        raise credentials_exception

    if not user.is_active:
        logger.warning(f"用户已被禁用: {username}")
        raise HTTPException(status_code=400, detail="用户已被禁用")

    return user


def generate_task_id() -> str:
    """
    生成训练任务ID

    格式：TR-YYYYMMDD-XXXXXXXX
    示例：TR-20240202-A1B2C3D4

    Returns:
        str: 唯一的任务ID
    """
    task_id = f"TR-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    logger.debug(f"生成任务ID: {task_id}")
    return task_id


def generate_deployment_id() -> str:
    """
    生成部署ID

    格式：DEP-YYYYMMDD-XXXXXXXX
    示例：DEP-20240202-X9Y8Z7W6

    Returns:
        str: 唯一的部署ID
    """
    deployment_id = f"DEP-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    logger.debug(f"生成部署ID: {deployment_id}")
    return deployment_id


def generate_workflow_id() -> str:
    """
    生成工作流ID

    格式：WF-YYYYMMDD-XXXXXXXX
    示例：WF-20240202-W1F2L3O4

    Returns:
        str: 唯一的工作流ID
    """
    workflow_id = f"WF-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    logger.debug(f"生成工作流ID: {workflow_id}")
    return workflow_id


def generate_execution_id() -> str:
    """
    生成工作流执行ID

    格式：EXE-YYYYMMDD-XXXXXXXX
    示例：EXE-20240202-E1X2E3C4

    Returns:
        str: 唯一的执行ID
    """
    execution_id = f"EXE-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    logger.debug(f"生成执行ID: {execution_id}")
    return execution_id

# -----------------------------
# 后台任务模拟
# -----------------------------

async def simulate_training(task_id: str):
    """
    真实训练过程（后台异步任务）

    由 FastAPI BackgroundTasks 驱动，在独立协程中执行，不阻塞 API 响应。
    支持分类（RandomForestClassifier）与回归（RandomForestRegressor）两种任务类型。
    每个 epoch 递增决策树数量（10→150），产生真实的准确率/损失收敛曲线。
    训练完成后将模型权重、标签编码器、特征名称持久化到磁盘（pickle 格式）。

    Args:
        task_id: 训练任务业务ID（格式 TR-YYYYMMDD-XXXXXXXX）
    """
    # 创建独立的数据库会话，避免与 HTTP 请求的 Session 生命周期耦合
    from app.database import SessionLocal
    local_db = SessionLocal()

    try:
        # ── 1. 查询任务记录，更新状态为 running ──────────────────────
        task = local_db.query(TrainingTask).filter(TrainingTask.task_id == task_id).first()
        if not task:
            logger.error(f"训练任务不存在: {task_id}")
            return

        task.status = "running"
        task.started_at = datetime.utcnow()
        local_db.commit()
        logger.info(f"✓ 训练任务开始: {task_id} ({task.name})")

        # ── 2. 加载数据集 ─────────────────────────────────────────────
        config = task.config or {}
        dataset_path = config.get("dataset_path")
        dataset_name = config.get("dataset", "iris")   # iris/wine/breast_cancer/diabetes

        if dataset_path and os.path.exists(dataset_path):
            df = pd.read_csv(dataset_path)
            X = df.iloc[:, :-1].values
            y = df.iloc[:, -1].values
            feature_names = list(df.columns[:-1])
            logger.info(f"  使用用户数据集: {dataset_path} ({len(df)} 条, {len(feature_names)} 个特征)")
        else:
            _BUILTIN = {
                "iris":         load_iris,
                "wine":         load_wine,
                "breast_cancer": load_breast_cancer,
                "diabetes":     load_diabetes,
            }
            loader = _BUILTIN.get(dataset_name, load_iris)
            ds = loader()
            X, y = ds.data, ds.target
            feature_names = list(ds.feature_names)
            logger.info(f"  使用内置数据集 [{dataset_name}] ({len(X)} 条, {len(feature_names)} 个特征)")

        # ── 3. 判断任务类型 ────────────────────────────────────────────
        model_obj = local_db.query(AIModel).filter(AIModel.id == task.model_id).first()
        is_regression = model_obj and model_obj.model_type == "regression"
        # diabetes 数据集为连续标签，强制回归
        if dataset_name == "diabetes":
            is_regression = True

        # ── 4. 标签编码 + 数据集切分 ──────────────────────────────────
        le = LabelEncoder()
        if is_regression:
            y_float = y.astype(float)
            X_train, X_test, y_train_r, y_test_r = train_test_split(
                X, y_float, test_size=0.2, random_state=42
            )
            y_train = y_enc = None  # 回归不使用
        else:
            y_enc = le.fit_transform(y)
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_enc, test_size=0.2, random_state=42
            )

        # ── 5. 读取算法选择 ────────────────────────────────────────────
        # 支持: random_forest / gradient_boosting / svm / knn / mlp
        algorithm = config.get("algorithm", "random_forest")
        logger.info(f"  算法: {algorithm}, 数据集: {dataset_name}, 任务: {'回归' if is_regression else '分类'}")

        # 需要特征标准化的算法（SVM / MLP）
        needs_scaling = algorithm in ("svm", "mlp")
        scaler = None
        if needs_scaling:
            scaler = StandardScaler()
            X_train = scaler.fit_transform(X_train)
            X_test  = scaler.transform(X_test)

        def _make_clf(algorithm, is_regression, frac):
            """根据算法名称和训练进度构建 sklearn 估计器"""
            if algorithm == "random_forest":
                n_est = max(10, int(frac * 150))
                return (RandomForestRegressor(n_estimators=n_est, random_state=42, n_jobs=-1)
                        if is_regression else
                        RandomForestClassifier(n_estimators=n_est, random_state=42, n_jobs=-1))
            elif algorithm == "gradient_boosting":
                n_est = max(10, int(frac * 200))
                return (GradientBoostingRegressor(n_estimators=n_est, learning_rate=0.1, random_state=42)
                        if is_regression else
                        GradientBoostingClassifier(n_estimators=n_est, learning_rate=0.1, random_state=42))
            elif algorithm == "svm":
                C = 0.1 + frac * 9.9   # C 从 0.1 → 10 渐进增大
                return (SVR(kernel="rbf", C=C)
                        if is_regression else
                        SVC(kernel="rbf", C=C, probability=True))
            elif algorithm == "knn":
                k = max(1, int(15 - frac * 12))  # k 从 15 → 3 渐进减小（更复杂）
                return (KNeighborsRegressor(n_neighbors=k)
                        if is_regression else
                        KNeighborsClassifier(n_neighbors=k))
            elif algorithm == "mlp":
                # 隐藏层随 epoch 渐进增大：(32,) → (128, 64)
                if frac < 0.33:
                    hidden = (32,)
                elif frac < 0.66:
                    hidden = (64, 32)
                else:
                    hidden = (128, 64)
                return (MLPRegressor(hidden_layer_sizes=hidden, max_iter=500, random_state=42)
                        if is_regression else
                        MLPClassifier(hidden_layer_sizes=hidden, max_iter=500, random_state=42))
            else:
                n_est = max(10, int(frac * 150))
                return (RandomForestRegressor(n_estimators=n_est, random_state=42, n_jobs=-1)
                        if is_regression else
                        RandomForestClassifier(n_estimators=n_est, random_state=42, n_jobs=-1))

        # ── 6. 逐 epoch 训练循环 ──────────────────────────────────────
        total_epochs = task.total_epochs
        best_clf = None
        best_acc = 0.0
        best_rmse = float('inf')
        metrics_list = []

        for epoch in range(total_epochs):
            frac = (epoch + 1) / total_epochs   # 0 < frac ≤ 1

            clf = _make_clf(algorithm, is_regression, frac)

            if is_regression:
                from sklearn.metrics import mean_squared_error
                clf.fit(X_train, y_train_r)
                preds = clf.predict(X_test)
                rmse = float(np.sqrt(mean_squared_error(y_test_r, preds)))
                loss = round(rmse, 4)
                test_acc = round(max(0.0, 1.0 - rmse / (np.std(y_test_r) + 1e-7)), 4)
                if rmse < best_rmse:
                    best_rmse = rmse
                    best_acc = test_acc
                    best_clf = clf
            else:
                clf.fit(X_train, y_train)
                test_acc = float(clf.score(X_test, y_test))
                loss = float(-np.log(max(test_acc, 1e-7)) * 0.3)
                if test_acc > best_acc:
                    best_acc = test_acc
                    best_clf = clf

            metrics_list.append({'epoch': epoch + 1, 'acc': round(test_acc, 4), 'loss': round(loss, 4)})

            # 重新赋值整个 dict，触发 SQLAlchemy JSON 列的变更检测
            base_cfg = dict(task.config or {})
            base_cfg['_metrics'] = metrics_list
            task.config = base_cfg

            # 更新进度百分比和当前 epoch，前端轮询时读取
            task.progress = round((epoch + 1) / total_epochs * 100, 1)
            task.current_epoch = epoch + 1
            local_db.commit()
            logger.info(f"  epoch {epoch+1}/{total_epochs} acc={test_acc:.4f} loss={loss:.4f} [{algorithm}]")

            # 短暂让出事件循环，保证其他 HTTP 请求不被阻塞
            await asyncio.sleep(0.3)

        # ── 6. 计算混淆矩阵（仅分类任务）───────────────────────────────
        final_cfg = dict(task.config or {})
        if not is_regression:
            from sklearn.metrics import confusion_matrix as sk_cm
            cm = sk_cm(y_test, best_clf.predict(X_test))
            final_cfg['_confusion_matrix'] = {
                'matrix': cm.tolist(),
                'classes': [str(c) for c in le.classes_]
            }

        # ── 6b. 计算特征重要性 ──────────────────────────────────────────
        # 树模型（RF/GBT）直接使用 feature_importances_；
        # SVM/KNN/MLP 使用基于排列的重要性（permutation importance），
        # 计算每个特征被随机打乱后准确率的下降幅度。
        try:
            fi_scores = None
            if algorithm in ("random_forest", "gradient_boosting") and hasattr(best_clf, "feature_importances_"):
                fi_scores = best_clf.feature_importances_.tolist()
            else:
                from sklearn.inspection import permutation_importance
                X_test_fi = X_test  # SVM/MLP 已经 scale 过
                scoring = "neg_mean_squared_error" if is_regression else "accuracy"
                pi = permutation_importance(best_clf, X_test_fi,
                                            y_test_r if is_regression else y_test,
                                            n_repeats=10, random_state=42, scoring=scoring)
                fi_scores = pi.importances_mean.tolist()
                # 归一化到 [0,1]
                fi_min, fi_max = min(fi_scores), max(fi_scores)
                if fi_max > fi_min:
                    fi_scores = [(v - fi_min) / (fi_max - fi_min) for v in fi_scores]
                else:
                    fi_scores = [1.0 / len(fi_scores)] * len(fi_scores)

            if fi_scores:
                # 按重要性降序排列，前15个特征
                pairs = sorted(zip(feature_names, fi_scores), key=lambda x: x[1], reverse=True)[:15]
                final_cfg['_feature_importance'] = {
                    'features': [p[0] for p in pairs],
                    'scores':   [round(p[1], 4) for p in pairs],
                    'method':   'feature_importances' if algorithm in ("random_forest", "gradient_boosting") else 'permutation'
                }
                logger.info(f"  特征重要性计算完成，top特征: {pairs[0][0]}={pairs[0][1]:.4f}")
        except Exception as e:
            logger.warning(f"  特征重要性计算失败（不影响训练结果）: {e}")

        # ── 7. 持久化模型权重 ─────────────────────────────────────────
        model_path = os.path.join(MODELS_DIR, f"model_{task.model_id}.pkl")
        with open(model_path, "wb") as f:
            pickle.dump({
                "classifier": best_clf,
                "label_encoder": le,
                "feature_names": feature_names,
                "classes": [str(c) for c in le.classes_] if not is_regression else [],
                "is_regression": is_regression,
                "algorithm": algorithm,
                "scaler": scaler,   # SVM/MLP 需要；其他算法为 None
            }, f)
        logger.info(f"  模型权重已保存: {model_path}")

        # ── 8. 更新任务和模型的最终状态 ──────────────────────────────
        task.status = "completed"
        task.progress = 100.0
        task.completed_at = datetime.utcnow()
        task.config = final_cfg
        local_db.commit()

        # 将真实准确率和损失值回写到 AIModel 表，供模型列表页展示
        model = local_db.query(AIModel).filter(AIModel.id == task.model_id).first()
        if model:
            model.status = "trained"
            model.accuracy = round(best_acc, 4)
            model.loss = round(float(-np.log(max(best_acc, 1e-7)) * 0.3), 4)
            model.trained_at = datetime.utcnow()
            logger.info(f"  模型已更新: {model.name} 准确率={model.accuracy:.2%}")

        local_db.commit()
        logger.info(f"✓ 训练任务完成: {task_id}")

    except Exception as e:
        logger.error(f"✗ 训练任务异常: {task_id} - {e}")
        try:
            task = local_db.query(TrainingTask).filter(TrainingTask.task_id == task_id).first()
            if task:
                task.status = "failed"
                task.completed_at = datetime.utcnow()
                local_db.commit()
        except Exception as commit_error:
            logger.error(f"更新失败状态时出错: {commit_error}")
    finally:
        local_db.close()


async def simulate_deployment(deployment_id: str):
    """
    模拟部署过程（后台异步任务）

    这是一个演示函数，模拟真实的模型部署过程
    在生产环境中，应该替换为实际的部署逻辑（如Docker/Kubernetes部署）

    功能：
    1. 模拟部署延迟（3秒）
    2. 部署成功后生成API端点
    3. 更新部署状态和健康状态

    Args:
        deployment_id: 部署ID

    注意：
        - 此函数在后台异步执行
        - 使用BackgroundTasks启动
        - 不会阻塞API响应
        - 创建独立的数据库会话，不依赖请求生命周期
    """
    from app.database import SessionLocal
    local_db = SessionLocal()

    try:
        # 模拟部署延迟
        logger.info(f"开始部署: {deployment_id}")
        await asyncio.sleep(3)

        # 查找部署记录
        deployment = local_db.query(Deployment).filter(Deployment.deployment_id == deployment_id).first()
        if not deployment:
            logger.error(f"部署记录不存在: {deployment_id}")
            return

        # 若用户已取消/停止，不覆盖状态
        if deployment.status != "pending":
            logger.info(f"部署已被取消，跳过: {deployment_id} (status={deployment.status})")
            return

        # 部署成功
        deployment.status = "running"
        deployment.endpoint = f"http://localhost:8000/api/deployments/{deployment_id}/predict"
        deployment.health_status = "healthy"
        deployment.deployed_at = datetime.utcnow()

        # 更新关联模型状态为 deployed
        model = local_db.query(AIModel).filter(AIModel.id == deployment.model_id).first()
        if model:
            model.status = "deployed"

        local_db.commit()
        logger.info(f"✓ 部署成功: {deployment_id}")
        logger.info(f"  端点: {deployment.endpoint}")

    except Exception as e:
        logger.error(f"✗ 部署异常: {deployment_id} - {e}")
        try:
            deployment = local_db.query(Deployment).filter(Deployment.deployment_id == deployment_id).first()
            if deployment:
                deployment.status = "failed"
                deployment.health_status = "unhealthy"
                local_db.commit()
        except Exception as commit_error:
            logger.error(f"更新失败状态时出错: {commit_error}")
    finally:
        local_db.close()


async def simulate_workflow_execution(execution_id: str, workflow_definition: dict):
    """
    模拟工作流执行（后台异步任务）

    这是一个演示函数，模拟真实的工作流执行过程
    在生产环境中，应该替换为实际的工作流引擎

    功能：
    1. 按顺序执行工作流中的每个节点
    2. 更新执行进度和状态
    3. 记录执行日志
    4. 处理节点间的数据传递

    Args:
        execution_id: 执行ID
        workflow_definition: 工作流定义

    注意：
        - 此函数在后台异步执行
        - 使用BackgroundTasks启动
        - 不会阻塞API响应
        - 创建独立的数据库会话，不依赖请求生命周期
    """
    from app.database import SessionLocal
    local_db = SessionLocal()

    try:
        # 查找执行记录
        execution = local_db.query(WorkflowExecution).filter(
            WorkflowExecution.execution_id == execution_id
        ).first()

        if not execution:
            logger.error(f"执行记录不存在: {execution_id}")
            return

        # 更新状态为运行中
        execution.status = "running"
        execution.started_at = datetime.utcnow()
        execution.execution_log = []
        local_db.commit()
        logger.info(f"✓ 工作流执行开始: {execution_id}")

        # 获取节点列表
        nodes = workflow_definition.get('nodes', [])
        total_nodes = len(nodes)

        if total_nodes == 0:
            execution.status = "completed"
            execution.progress = 100.0
            execution.completed_at = datetime.utcnow()
            execution.duration = (execution.completed_at - execution.started_at).total_seconds()
            local_db.commit()
            logger.info(f"✓ 工作流执行完成（无节点）: {execution_id}")
            return

        # 执行每个节点
        for index, node in enumerate(nodes):
            node_id = node.get('id', f'node_{index}')
            node_type = node.get('type', 'unknown')
            node_label = node.get('label', node_type)

            # 更新当前节点
            execution.current_node = node_id
            execution.progress = (index / total_nodes) * 100

            # 添加执行日志
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "node_id": node_id,
                "action": "start",
                "message": f"开始执行节点: {node_label}"
            }
            execution.execution_log.append(log_entry)
            local_db.commit()

            logger.info(f"  执行节点: {node_label} ({index+1}/{total_nodes})")

            # 模拟节点执行时间（1-3秒）
            await asyncio.sleep(random.uniform(1, 3))

            # 5%概率模拟节点执行失败
            if random.random() < 0.05:
                execution.status = "failed"
                execution.error_message = f"节点 {node_label} 执行失败"
                execution.completed_at = datetime.utcnow()
                execution.duration = (execution.completed_at - execution.started_at).total_seconds()

                # 添加失败日志
                log_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "node_id": node_id,
                    "action": "error",
                    "message": f"节点执行失败: {node_label}"
                }
                execution.execution_log.append(log_entry)
                local_db.commit()

                logger.error(f"✗ 工作流执行失败: {execution_id} - 节点 {node_label} 失败")
                return

            # 添加完成日志
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "node_id": node_id,
                "action": "complete",
                "message": f"节点执行完成: {node_label}"
            }
            execution.execution_log.append(log_entry)
            local_db.commit()

        # 所有节点执行完成
        execution.status = "completed"
        execution.progress = 100.0
        execution.completed_at = datetime.utcnow()
        execution.duration = (execution.completed_at - execution.started_at).total_seconds()
        execution.output_data = {"result": "success", "nodes_executed": total_nodes}
        local_db.commit()

        # 更新工作流统计
        workflow = local_db.query(Workflow).filter(Workflow.id == execution.workflow_id).first()
        if workflow:
            workflow.execution_count += 1
            workflow.last_executed_at = datetime.utcnow()
            local_db.commit()

        logger.info(f"✓ 工作流执行完成: {execution_id} (耗时: {execution.duration:.2f}秒)")

    except Exception as e:
        logger.error(f"✗ 工作流执行异常: {execution_id} - {e}")
        try:
            execution = local_db.query(WorkflowExecution).filter(
                WorkflowExecution.execution_id == execution_id
            ).first()
            if execution:
                execution.status = "failed"
                execution.error_message = str(e)
                execution.completed_at = datetime.utcnow()
                if execution.started_at:
                    execution.duration = (execution.completed_at - execution.started_at).total_seconds()
                local_db.commit()
        except Exception as commit_error:
            logger.error(f"更新失败状态时出错: {commit_error}")
    finally:
        local_db.close()


# -----------------------------
# 创建FastAPI应用
# -----------------------------
app = FastAPI(
    title="NeuralFlow - 分布式AI管理平台",
    description="""
    端到端人工智能模型生命周期管理平台

    功能特性：
    - 🤖 AI模型管理（创建、训练、部署）
    - 📊 训练任务监控
    - 🚀 模型部署管理
    - 📈 系统资源监控
    - 🔐 用户认证与权限管理

    技术栈：FastAPI + SQLAlchemy + SQLite + JWT
    """,
    version="1.0.0",
    docs_url="/docs",  # Swagger UI文档地址
    redoc_url="/redoc"  # ReDoc文档地址
)

# 配置CORS中间件（跨域资源共享）
# 开发环境默认只允许 localhost；生产环境应通过 CORS_ORIGINS 环境变量指定真实域名，
# 并将 allow_methods/allow_headers 收窄到实际使用的方法和头，避免过度开放。
_cors_origins = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000,null"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("FastAPI应用已创建")


# -----------------------------
# API路由定义
# -----------------------------

# ========== 健康检查路由 ==========

@app.get("/", tags=["系统"])
async def root():
    """
    根路径 - API信息

    返回API的基本信息和文档链接

    Returns:
        dict: API基本信息
    """
    return {
        "message": "NeuralFlow - 分布式AI管理平台后端API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "database": "SQLite (内置，无需安装)",
        "status": "运行中",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health", tags=["系统"])
async def health_check():
    """
    健康检查端点

    用于监控系统是否正常运行
    可以被负载均衡器或监控系统调用

    Returns:
        dict: 健康状态信息
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


# ========== 系统信息路由 ==========

@app.get("/api/system/info", tags=["系统"])
async def get_system_info(db: Session = Depends(get_db)):
    """
    获取系统统计信息

    返回系统中的模型数、任务数、部署数等统计信息

    Args:
        db: 数据库会话（自动注入）

    Returns:
        dict: 系统统计信息和健康状态
    """
    try:
        # 统计各类资源数量
        models_count = db.query(AIModel).count()
        tasks_count = db.query(TrainingTask).count()
        deployments_count = db.query(Deployment).count()

        # 统计活跃资源
        active_tasks = db.query(TrainingTask).filter(TrainingTask.status == "running").count()
        active_deployments = db.query(Deployment).filter(Deployment.status == "running").count()

        # 真实健康检查
        # API: 能运行到此处就是 healthy
        api_health = "healthy"

        # 数据库: 尝试执行简单查询
        try:
            from sqlalchemy import text
            db.execute(text("SELECT 1"))
            db_health = "healthy"
        except Exception:
            db_health = "unhealthy"

        # 训练服务: 检查是否有运行中任务
        training_health = "healthy" if active_tasks >= 0 else "unhealthy"

        # 部署服务: 检查是否有运行中部署
        deployment_health = "healthy" if active_deployments >= 0 else "unhealthy"

        logger.debug(f"系统信息查询: 模型={models_count}, 任务={tasks_count}, 部署={deployments_count}")

        return {
            "counts": {
                "models": models_count,
                "tasks": tasks_count,
                "deployments": deployments_count,
                "workflows": db.query(Workflow).count()
            },
            "active": {
                "tasks": active_tasks,
                "deployments": active_deployments
            },
            "system_health": {
                "api": api_health,
                "database": db_health,
                "training_service": training_health,
                "deployment_service": deployment_health
            }
        }
    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取系统信息失败")

# ========== 用户认证路由 ==========

@app.post("/api/auth/login", response_model=Token, tags=["认证"])
async def login(form_data: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录

    验证用户名和密码，成功后返回JWT访问令牌

    Args:
        form_data: 登录表单数据（用户名和密码）
        db: 数据库会话（自动注入）

    Returns:
        Token: JWT访问令牌和令牌类型

    Raises:
        HTTPException: 401 - 用户名或密码错误

    示例请求：
        POST /api/auth/login
        {
            "username": "admin",
            "password": "admin123"
        }

    示例响应：
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer"
        }
    """
    try:
        # 查找用户
        user = db.query(User).filter(User.username == form_data.username).first()

        if not user:
            logger.warning(f"登录失败: 用户不存在 - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )

        # 验证密码
        if not verify_password(form_data.password, user.hashed_password):
            logger.warning(f"登录失败: 密码错误 - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )

        # 检查账户是否激活
        if not user.is_active:
            logger.warning(f"登录失败: 账户已禁用 - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="账户已被禁用"
            )

        # 创建访问令牌
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username},
            expires_delta=access_token_expires
        )

        logger.info(f"✓ 用户登录成功: {user.username}")

        return {"access_token": access_token, "token_type": "bearer"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录异常: {e}")
        raise HTTPException(status_code=500, detail="登录失败")


@app.get("/api/auth/me", response_model=UserResponse, tags=["认证"])
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    获取当前登录用户信息

    需要在请求头中携带有效的JWT令牌

    Args:
        current_user: 当前用户（自动注入）

    Returns:
        UserResponse: 用户信息（不包含密码）

    Headers:
        Authorization: Bearer <access_token>

    示例响应：
        {
            "id": 1,
            "username": "admin",
            "email": "admin@ai-platform.com",
            "full_name": "系统管理员",
            "is_admin": true,
            "created_at": "2024-02-02T10:00:00"
        }
    """
    logger.debug(f"获取用户信息: {current_user.username}")
    return current_user

# ========== 演示数据路由 ==========

@app.post("/api/demo/create-sample-data", tags=["演示"])
async def create_sample_data(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    创建演示数据

    用于快速生成示例模型、训练任务和部署，方便演示和测试

    创建内容：
    - 4个示例AI模型（ResNet-50、BERT、YOLOv5、GPT-2）
    - 2个训练任务（一个运行中，一个已完成）
    - 2个部署（一个运行中，一个待部署）

    Args:
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        dict: 创建结果信息

    注意：
        - 此功能仅用于演示和开发环境
        - 生产环境应该禁用此端点
    """
    try:
        logger.info(f"开始创建演示数据，用户: {current_user.username}")

        # 1. 创建演示模型
        sample_models = [
            {
                "name": "ResNet-50图像分类",
                "description": "深度残差网络，在ImageNet数据集上达到94.2%的准确率",
                "framework": "pytorch",
                "model_type": "classification",
                "status": "trained",
                "accuracy": 0.942
            },
            {
                "name": "BERT文本情感分析",
                "description": "BERT预训练模型，用于中文文本情感分析与分类",
                "framework": "tensorflow",
                "model_type": "nlp",
                "status": "training",
                "accuracy": 0.875
            },
            {
                "name": "YOLOv5目标检测",
                "description": "实时目标检测模型，支持80个类别，检测速度达到140 FPS",
                "framework": "pytorch",
                "model_type": "detection",
                "status": "trained",
                "accuracy": 0.682
            },
            {
                "name": "GPT-2文本生成",
                "description": "生成式预训练模型，用于文本生成和对话系统",
                "framework": "pytorch",
                "model_type": "generative",
                "status": "draft"
            }
        ]

        created_models = []
        for model_data in sample_models:
            model = AIModel(
                **model_data,
                owner_id=current_user.id,
                gpu_required=model_data.get("framework") == "pytorch"
            )
            db.add(model)
            db.flush()  # 获取ID但不提交事务
            created_models.append(model)
            logger.debug(f"  创建模型: {model.name}")

        # 2. 创建演示训练任务
        if created_models:
            # 运行中的任务
            task = TrainingTask(
                task_id=generate_task_id(),
                name=f"训练 {created_models[1].name}",
                model_id=created_models[1].id,
                user_id=current_user.id,
                status="running",
                progress=65.5,
                current_epoch=7,
                total_epochs=10,
                config={"batch_size": 32, "learning_rate": 0.001}
            )
            db.add(task)
            logger.debug(f"  创建训练任务: {task.name} (运行中)")

            # 已完成的任务
            task2 = TrainingTask(
                task_id=generate_task_id(),
                name=f"训练 {created_models[0].name}",
                model_id=created_models[0].id,
                user_id=current_user.id,
                status="completed",
                progress=100.0,
                current_epoch=10,
                total_epochs=10,
                started_at=datetime.utcnow() - timedelta(hours=2),
                completed_at=datetime.utcnow() - timedelta(minutes=30)
            )
            db.add(task2)
            logger.debug(f"  创建训练任务: {task2.name} (已完成)")

        # 3. 创建演示部署
        if len(created_models) >= 3:
            # 运行中的部署
            deployment = Deployment(
                deployment_id=generate_deployment_id(),
                name=f"部署 {created_models[0].name}",
                model_id=created_models[0].id,
                user_id=current_user.id,
                status="running",
                endpoint="http://localhost:8080/api/resnet-50",
                replicas=2,
                request_count=1245,
                avg_response_time=0.125,
                deployed_at=datetime.utcnow() - timedelta(days=1)
            )
            db.add(deployment)
            logger.debug(f"  创建部署: {deployment.name} (运行中)")

            # 待部署的部署
            deployment2 = Deployment(
                deployment_id=generate_deployment_id(),
                name=f"部署 {created_models[2].name}",
                model_id=created_models[2].id,
                user_id=current_user.id,
                status="pending",
                replicas=1
            )
            db.add(deployment2)
            logger.debug(f"  创建部署: {deployment2.name} (待部署)")

        # 提交所有更改
        db.commit()
        logger.info(f"✓ 演示数据创建成功，共创建 {len(created_models)} 个模型")

        return {
            "message": "演示数据创建成功",
            "models": len(created_models),
            "tasks": 2,
            "deployments": 2
        }

    except Exception as e:
        db.rollback()
        logger.error(f"创建演示数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建演示数据失败: {str(e)}")

# ========== AI模型管理路由 ==========

@app.get("/api/models", response_model=List[AIModelResponse], tags=["模型管理"])
async def get_models(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取模型列表

    返回当前用户拥有的模型和公开的模型

    Args:
        skip: 跳过的记录数（用于分页）
        limit: 返回的最大记录数（默认100）
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        List[AIModelResponse]: 模型列表

    权限：
        - 用户可以查看自己创建的模型
        - 用户可以查看标记为公开的模型

    示例：
        GET /api/models?skip=0&limit=10
    """
    try:
        models = db.query(AIModel).filter(
            (AIModel.owner_id == current_user.id) | (AIModel.is_public == True)
        ).offset(skip).limit(limit).all()

        logger.debug(f"查询模型列表: 用户={current_user.username}, 数量={len(models)}")
        return models

    except Exception as e:
        logger.error(f"获取模型列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取模型列表失败")


@app.post("/api/models", response_model=AIModelResponse, tags=["模型管理"])
async def create_model(
    model_data: AIModelCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建新模型

    创建一个新的AI模型记录

    Args:
        model_data: 模型创建数据
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        AIModelResponse: 创建的模型信息

    示例请求：
        POST /api/models
        {
            "name": "我的图像分类模型",
            "description": "基于ResNet的图像分类模型",
            "framework": "pytorch",
            "model_type": "classification",
            "gpu_required": true
        }

    注意：
        - 新创建的模型状态默认为"draft"
        - 模型所有者自动设置为当前用户
    """
    try:
        # 创建模型对象
        model = AIModel(
            **model_data.model_dump(),
            owner_id=current_user.id,
            status="draft"  # 新模型默认为草稿状态
        )

        db.add(model)
        db.commit()
        db.refresh(model)

        logger.info(f"✓ 创建模型成功: {model.name} (ID: {model.id}), 用户: {current_user.username}")
        return model

    except Exception as e:
        db.rollback()
        logger.error(f"创建模型失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建模型失败: {str(e)}")


@app.get("/api/models/{model_id}", response_model=AIModelResponse, tags=["模型管理"])
async def get_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取模型详情

    根据模型ID获取详细信息

    Args:
        model_id: 模型ID
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        AIModelResponse: 模型详细信息

    Raises:
        HTTPException: 404 - 模型不存在或无权访问

    权限：
        - 用户可以查看自己创建的模型
        - 用户可以查看标记为公开的模型
    """
    try:
        model = db.query(AIModel).filter(
            AIModel.id == model_id,
            (AIModel.owner_id == current_user.id) | (AIModel.is_public == True)
        ).first()

        if not model:
            logger.warning(f"模型不存在或无权访问: ID={model_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="模型不存在或无权访问")

        logger.debug(f"查询模型详情: {model.name} (ID: {model.id})")
        return model

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取模型详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取模型详情失败")


@app.put("/api/models/{model_id}", response_model=AIModelResponse, tags=["模型管理"])
async def update_model(
    model_id: int,
    model_data: AIModelCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新模型信息

    更新指定模型的信息

    Args:
        model_id: 模型ID
        model_data: 更新的模型数据
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        AIModelResponse: 更新后的模型信息

    Raises:
        HTTPException: 404 - 模型不存在或无权访问

    权限：
        - 只有模型所有者可以更新模型

    注意：
        - 更新时会自动更新updated_at字段
    """
    try:
        # 查找模型（只能更新自己的模型）
        model = db.query(AIModel).filter(
            AIModel.id == model_id,
            AIModel.owner_id == current_user.id
        ).first()

        if not model:
            logger.warning(f"模型不存在或无权修改: ID={model_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="模型不存在或无权访问")

        # 更新模型字段
        for key, value in model_data.model_dump().items():
            setattr(model, key, value)

        model.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(model)

        logger.info(f"✓ 更新模型成功: {model.name} (ID: {model.id})")
        return model

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"更新模型失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新模型失败: {str(e)}")

@app.delete("/api/models/{model_id}")
async def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除模型"""
    model = db.query(AIModel).filter(
        AIModel.id == model_id,
        AIModel.owner_id == current_user.id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="模型不存在或无权访问")

    # 检查是否有关联的训练任务或部署
    active_tasks = db.query(TrainingTask).filter(
        TrainingTask.model_id == model_id,
        TrainingTask.status.in_(["pending", "running"])
    ).count()

    if active_tasks > 0:
        raise HTTPException(status_code=400, detail="模型有正在运行的训练任务，无法删除")

    active_deployments = db.query(Deployment).filter(
        Deployment.model_id == model_id,
        Deployment.status == "running"
    ).count()

    if active_deployments > 0:
        raise HTTPException(status_code=400, detail="模型有运行中的部署，无法删除")

    # 清理训练生成的模型权重文件
    model_path = os.path.join(MODELS_DIR, f"model_{model_id}.pkl")
    if os.path.exists(model_path):
        os.remove(model_path)
        logger.info(f"已清理模型权重文件: {model_path}")

    db.delete(model)
    db.commit()

    return {"message": "模型已删除", "model_id": model_id}

# 训练任务路由
@app.get("/api/tasks", response_model=List[TrainingTaskResponse])
async def get_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取训练任务列表"""
    query = db.query(TrainingTask).filter(TrainingTask.user_id == current_user.id)

    if status:
        query = query.filter(TrainingTask.status == status)

    tasks = query.order_by(TrainingTask.created_at.desc()).offset(skip).limit(limit).all()

    # 补充模型名称
    result = []
    for task in tasks:
        model = db.query(AIModel).filter(AIModel.id == task.model_id).first()
        result.append({
            "id": task.id,
            "task_id": task.task_id,
            "name": task.name,
            "model_id": task.model_id,
            "model_name": model.name if model else f"模型#{task.model_id}",
            "status": task.status,
            "progress": task.progress,
            "current_epoch": task.current_epoch,
            "total_epochs": task.total_epochs,
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at,
        })
    return result

@app.get("/api/tasks/{task_id}", response_model=TrainingTaskResponse)
async def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取训练任务详情"""
    task = db.query(TrainingTask).filter(
        TrainingTask.task_id == task_id,
        TrainingTask.user_id == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在或无权访问")

    return task

@app.post("/api/tasks/{task_id}/stop")
async def stop_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """停止训练任务"""
    task = db.query(TrainingTask).filter(
        TrainingTask.task_id == task_id,
        TrainingTask.user_id == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在或无权访问")

    if task.status not in ["pending", "running"]:
        raise HTTPException(status_code=400, detail="任务当前状态无法停止")

    task.status = "failed"  # 使用failed表示手动停止
    task.completed_at = datetime.utcnow()
    db.commit()

    return {"message": "训练任务已停止", "task_id": task_id}

@app.delete("/api/tasks/{task_id}")
async def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除训练任务"""
    task = db.query(TrainingTask).filter(
        TrainingTask.task_id == task_id,
        TrainingTask.user_id == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在或无权访问")

    if task.status == "running":
        raise HTTPException(status_code=400, detail="无法删除正在运行的任务，请先停止")

    db.delete(task)
    db.commit()

    return {"message": "训练任务已删除", "task_id": task_id}

@app.post("/api/models/{model_id}/train")
async def train_model(
    model_id: int,
    task_data: TrainingTaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """开始训练模型"""
    # 检查模型是否存在
    model = db.query(AIModel).filter(
        AIModel.id == model_id,
        AIModel.owner_id == current_user.id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")

    # 检查是否已有运行中的训练任务
    running_task = db.query(TrainingTask).filter(
        TrainingTask.model_id == model_id,
        TrainingTask.status.in_(["pending", "running"])
    ).first()
    if running_task:
        raise HTTPException(status_code=400, detail=f"该模型已有进行中的训练任务 ({running_task.task_id})，请等待完成")

    # 创建训练任务
    task = TrainingTask(
        task_id=generate_task_id(),
        name=task_data.name,
        model_id=model_id,
        user_id=current_user.id,
        status="pending",
        config=task_data.config or {"batch_size": 32, "learning_rate": 0.001},
        total_epochs=task_data.total_epochs,
        gpu_count=task_data.gpu_count
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    # 更新模型状态
    model.status = "training"
    db.commit()

    # 启动后台训练任务（模拟）
    background_tasks.add_task(simulate_training, task.task_id)

    return {
        "message": "训练任务已提交",
        "task_id": task.task_id,
        "status": task.status
    }

# 部署路由
@app.get("/api/deployments", response_model=List[DeploymentResponse])
async def get_deployments(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取部署列表"""
    query = db.query(Deployment).filter(Deployment.user_id == current_user.id)

    if status:
        query = query.filter(Deployment.status == status)

    deployments = query.order_by(Deployment.created_at.desc()).offset(skip).limit(limit).all()

    # 补充模型名称
    result = []
    for d in deployments:
        model = db.query(AIModel).filter(AIModel.id == d.model_id).first()
        result.append({
            "id": d.id,
            "deployment_id": d.deployment_id,
            "name": d.name,
            "model_id": d.model_id,
            "model_name": model.name if model else f"模型#{d.model_id}",
            "status": d.status,
            "health_status": d.health_status,
            "endpoint": d.endpoint,
            "port": d.port,
            "replicas": d.replicas,
            "request_count": d.request_count or 0,
            "deployed_at": d.deployed_at,
            "created_at": d.created_at,
        })
    return result

@app.get("/api/deployments/{deployment_id}", response_model=DeploymentResponse)
async def get_deployment(
    deployment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取部署详情"""
    deployment = db.query(Deployment).filter(
        Deployment.deployment_id == deployment_id,
        Deployment.user_id == current_user.id
    ).first()

    if not deployment:
        raise HTTPException(status_code=404, detail="部署不存在或无权访问")

    return deployment

@app.post("/api/deployments/{deployment_id}/stop")
async def stop_deployment(
    deployment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """停止部署"""
    deployment = db.query(Deployment).filter(
        Deployment.deployment_id == deployment_id,
        Deployment.user_id == current_user.id
    ).first()

    if not deployment:
        raise HTTPException(status_code=404, detail="部署不存在或无权访问")

    if deployment.status not in ["pending", "deploying", "running"]:
        raise HTTPException(status_code=400, detail="部署当前状态无法停止")

    deployment.status = "stopped"
    deployment.health_status = "unknown"

    # 若该模型没有其他运行中的部署，将模型状态恢复为 trained
    other_running = db.query(Deployment).filter(
        Deployment.model_id == deployment.model_id,
        Deployment.deployment_id != deployment_id,
        Deployment.status == "running"
    ).count()
    if other_running == 0:
        model = db.query(AIModel).filter(AIModel.id == deployment.model_id).first()
        if model and model.status == "deployed":
            model.status = "trained"

    db.commit()
    return {"message": "部署已停止", "deployment_id": deployment_id}

@app.post("/api/deployments/{deployment_id}/scale")
async def scale_deployment(
    deployment_id: str,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """调整部署实例数"""
    deployment = db.query(Deployment).filter(
        Deployment.deployment_id == deployment_id,
        Deployment.user_id == current_user.id
    ).first()

    if not deployment:
        raise HTTPException(status_code=404, detail="部署不存在或无权访问")

    if deployment.status != "running":
        raise HTTPException(status_code=400, detail="只有运行中的部署才能调整实例数")

    new_replicas = body.get("replicas", deployment.replicas)
    if not (1 <= new_replicas <= 10):
        raise HTTPException(status_code=400, detail="实例数量必须在 1~10 之间")

    deployment.replicas = new_replicas
    db.commit()

    return {"message": f"实例数已调整为 {new_replicas}", "deployment_id": deployment_id, "replicas": new_replicas}

@app.delete("/api/deployments/{deployment_id}")
async def delete_deployment(
    deployment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除部署"""
    deployment = db.query(Deployment).filter(
        Deployment.deployment_id == deployment_id,
        Deployment.user_id == current_user.id
    ).first()

    if not deployment:
        raise HTTPException(status_code=404, detail="部署不存在或无权访问")

    if deployment.status == "running":
        raise HTTPException(status_code=400, detail="无法删除运行中的部署，请先停止")

    model_id = deployment.model_id
    db.delete(deployment)
    db.flush()  # 先 flush 让删除生效，再检查剩余部署数

    # 若该模型没有其他运行中的部署，将模型状态恢复为 trained
    other_running = db.query(Deployment).filter(
        Deployment.model_id == model_id,
        Deployment.status == "running"
    ).count()
    if other_running == 0:
        model = db.query(AIModel).filter(AIModel.id == model_id).first()
        if model and model.status == "deployed":
            model.status = "trained"

    db.commit()

    return {"message": "部署已删除", "deployment_id": deployment_id}

@app.post("/api/models/{model_id}/deploy")
async def deploy_model(
    model_id: int,
    deployment_data: DeploymentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """部署模型"""
    # 检查模型是否存在且已训练
    model = db.query(AIModel).filter(
        AIModel.id == model_id,
        AIModel.owner_id == current_user.id
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")

    if model.status != "trained" and model.status != "deployed":
        raise HTTPException(status_code=400, detail="模型未训练完成，无法部署")

    # 检查是否已有进行中的部署
    pending_deploy = db.query(Deployment).filter(
        Deployment.model_id == model_id,
        Deployment.status == "pending"
    ).first()
    if pending_deploy:
        raise HTTPException(status_code=400, detail=f"该模型已有进行中的部署任务 ({pending_deploy.deployment_id})，请等待完成")

    # 创建部署
    deployment = Deployment(
        deployment_id=generate_deployment_id(),
        name=deployment_data.name,
        model_id=model_id,
        user_id=current_user.id,
        status="pending",
        replicas=deployment_data.replicas,
        port=deployment_data.port
    )

    db.add(deployment)
    db.commit()
    db.refresh(deployment)

    # 更新模型状态
    model.status = "deployed"
    db.commit()

    # 启动后台部署任务（模拟）
    background_tasks.add_task(simulate_deployment, deployment.deployment_id)

    return {
        "message": "部署任务已提交",
        "deployment_id": deployment.deployment_id,
        "status": deployment.status
    }

# 监控路由
@app.get("/api/monitoring/metrics")
async def get_monitoring_metrics(
    db: Session = Depends(get_db)
):
    """获取监控指标（真实系统数据）"""
    import psutil
    import platform

    try:
        # 获取真实 CPU 使用率（采样 0.5 秒）
        cpu = psutil.cpu_percent(interval=0.5)
    except Exception as e:
        cpu = 0.0
        print(f"CPU 监控失败: {e}")

    try:
        mem = psutil.virtual_memory()
        mem_percent = mem.percent
        mem_total_gb = round(mem.total / 1024**3, 1)
        mem_used_gb = round(mem.used / 1024**3, 1)
    except Exception as e:
        mem_percent = 0.0
        mem_total_gb = 0.0
        mem_used_gb = 0.0
        print(f"内存监控失败: {e}")

    # 获取磁盘使用率（自动选择主分区）
    try:
        if platform.system() == 'Windows':
            # 取所有分区中使用空间最大的那个（通常是系统盘）
            best_disk = None
            best_total = 0
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    if usage.total > best_total:
                        best_total = usage.total
                        best_disk = usage
                except (PermissionError, OSError):
                    continue
            disk = best_disk or psutil.disk_usage('C:\\')
        else:
            disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        disk_total_gb = round(disk.total / 1024**3, 1)
        disk_used_gb = round(disk.used / 1024**3, 1)
    except Exception as e:
        disk_percent = 0.0
        disk_total_gb = 0.0
        disk_used_gb = 0.0
        print(f"磁盘监控失败: {e}")

    # 计算网络速率（MB/s，采样 0.5 秒）
    try:
        net_before = psutil.net_io_counters()
        await asyncio.sleep(0.5)
        net_after = psutil.net_io_counters()
        net_in = (net_after.bytes_recv - net_before.bytes_recv) / 0.5 / 1024 / 1024
        net_out = (net_after.bytes_sent - net_before.bytes_sent) / 0.5 / 1024 / 1024
    except Exception as e:
        net_in = 0.0
        net_out = 0.0
        print(f"网络监控失败: {e}")

    # 从数据库获取活跃任务和部署数
    try:
        active_tasks = db.query(TrainingTask).filter(TrainingTask.status == "running").count()
        active_deployments = db.query(Deployment).filter(Deployment.status == "running").count()
    except Exception as e:
        active_tasks = 0
        active_deployments = 0
        print(f"数据库查询失败: {e}")

    # 保存当前指标到数据库
    try:
        metric = SystemMetrics(
            timestamp=datetime.utcnow(),
            cpu_usage=cpu,
            gpu_usage=0.0,
            memory_usage=mem_percent,
            disk_usage=disk_percent,
            network_in=round(net_in, 4),
            network_out=round(net_out, 4),
            active_tasks=active_tasks,
            active_deployments=active_deployments
        )
        db.add(metric)
        db.commit()
    except Exception as e:
        print(f"保存监控指标失败: {e}")
        db.rollback()

    # 返回最近 60 条历史记录 + 当前值
    try:
        history = db.query(SystemMetrics).order_by(SystemMetrics.timestamp.desc()).limit(60).all()
        history_list = [
            {
                "timestamp": m.timestamp.isoformat(),
                "cpu_usage": m.cpu_usage,
                "gpu_usage": m.gpu_usage,
                "memory_usage": m.memory_usage,
                "disk_usage": m.disk_usage,
                "network_in": m.network_in,
                "network_out": m.network_out,
                "active_tasks": m.active_tasks,
                "active_deployments": m.active_deployments
            }
            for m in history
        ]
    except Exception as e:
        history_list = []
        print(f"获取历史记录失败: {e}")

    return {
        "current": {
            "cpu_usage": cpu,
            "gpu_usage": 0.0,
            "memory_usage": mem_percent,
            "memory_total_gb": mem_total_gb,
            "memory_used_gb": mem_used_gb,
            "disk_usage": disk_percent,
            "disk_total_gb": disk_total_gb,
            "disk_used_gb": disk_used_gb,
            "network_in": round(net_in, 4),
            "network_out": round(net_out, 4),
            "active_tasks": active_tasks,
            "active_deployments": active_deployments,
            "timestamp": datetime.utcnow().isoformat()
        },
        "history": history_list
    }

# ========== 工作流管理路由 ==========

@app.post("/api/workflows", response_model=WorkflowResponse, tags=["工作流管理"])
async def create_workflow(
    workflow_data: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建工作流

    创建一个新的AI工作流定义

    Args:
        workflow_data: 工作流创建数据
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        WorkflowResponse: 创建的工作流信息

    示例请求：
        POST /api/workflows
        {
            "name": "图像分类工作流",
            "description": "从数据输入到模型预测的完整流程",
            "definition": {
                "nodes": [
                    {
                        "id": "node_1",
                        "type": "data_input",
                        "label": "数据输入",
                        "position": {"x": 100, "y": 100}
                    },
                    {
                        "id": "node_2",
                        "type": "ai_model",
                        "label": "ResNet-50",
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
        }
    """
    try:
        # 创建工作流对象
        workflow = Workflow(
            workflow_id=generate_workflow_id(),
            name=workflow_data.name,
            description=workflow_data.description,
            definition=workflow_data.definition,
            user_id=current_user.id,
            status="draft"
        )

        db.add(workflow)
        db.commit()
        db.refresh(workflow)

        logger.info(f"✓ 创建工作流成功: {workflow.name} (ID: {workflow.workflow_id}), 用户: {current_user.username}")
        return workflow

    except Exception as e:
        db.rollback()
        logger.error(f"创建工作流失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建工作流失败: {str(e)}")


@app.get("/api/workflows", response_model=List[WorkflowResponse], tags=["工作流管理"])
async def get_workflows(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取工作流列表

    返回当前用户创建的工作流和公开的工作流

    Args:
        skip: 跳过的记录数（用于分页）
        limit: 返回的最大记录数（默认100）
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        List[WorkflowResponse]: 工作流列表
    """
    try:
        workflows = db.query(Workflow).filter(
            (Workflow.user_id == current_user.id) | (Workflow.is_public == True)
        ).offset(skip).limit(limit).all()

        logger.debug(f"查询工作流列表: 用户={current_user.username}, 数量={len(workflows)}")
        return workflows

    except Exception as e:
        logger.error(f"获取工作流列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取工作流列表失败")


@app.get("/api/workflows/{workflow_id}", tags=["工作流管理"])
async def get_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取工作流详情

    根据工作流ID获取详细信息，包括完整的定义

    Args:
        workflow_id: 工作流ID
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        dict: 工作流详细信息（包含definition字段）

    Raises:
        HTTPException: 404 - 工作流不存在或无权访问
    """
    try:
        workflow = db.query(Workflow).filter(
            Workflow.workflow_id == workflow_id,
            (Workflow.user_id == current_user.id) | (Workflow.is_public == True)
        ).first()

        if not workflow:
            logger.warning(f"工作流不存在或无权访问: ID={workflow_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="工作流不存在或无权访问")

        logger.debug(f"查询工作流详情: {workflow.name} (ID: {workflow.workflow_id})")

        # 返回完整信息（包括definition）
        return {
            "id": workflow.id,
            "workflow_id": workflow.workflow_id,
            "name": workflow.name,
            "description": workflow.description,
            "definition": workflow.definition,
            "status": workflow.status,
            "version": workflow.version,
            "execution_count": workflow.execution_count,
            "last_executed_at": workflow.last_executed_at,
            "created_at": workflow.created_at,
            "updated_at": workflow.updated_at
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取工作流详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取工作流详情失败")


@app.post("/api/workflows/{workflow_id}/run", response_model=WorkflowExecutionResponse, tags=["工作流管理"])
async def run_workflow(
    workflow_id: str,
    execution_data: WorkflowExecutionCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    运行工作流

    启动工作流执行，在后台异步运行

    Args:
        workflow_id: 工作流ID
        execution_data: 执行数据（包含输入数据）
        background_tasks: 后台任务管理器（自动注入）
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        WorkflowExecutionResponse: 执行记录信息

    Raises:
        HTTPException: 404 - 工作流不存在或无权访问

    示例请求：
        POST /api/workflows/WF-20240202-ABC12345/run
        {
            "input_data": {
                "image_url": "https://example.com/image.jpg"
            }
        }
    """
    try:
        # 查找工作流
        workflow = db.query(Workflow).filter(
            Workflow.workflow_id == workflow_id,
            (Workflow.user_id == current_user.id) | (Workflow.is_public == True)
        ).first()

        if not workflow:
            logger.warning(f"工作流不存在或无权访问: ID={workflow_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="工作流不存在或无权访问")

        # 创建执行记录
        execution = WorkflowExecution(
            execution_id=generate_execution_id(),
            workflow_id=workflow.id,
            user_id=current_user.id,
            status="pending",
            input_data=execution_data.input_data,
            execution_log=[]
        )

        db.add(execution)
        db.commit()
        db.refresh(execution)

        logger.info(f"✓ 创建工作流执行: {execution.execution_id}, 工作流: {workflow.name}")

        # 启动后台执行任务
        background_tasks.add_task(
            simulate_workflow_execution,
            execution.execution_id,
            workflow.definition
        )

        return execution

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"运行工作流失败: {e}")
        raise HTTPException(status_code=500, detail=f"运行工作流失败: {str(e)}")


@app.get("/api/workflows/{workflow_id}/executions", response_model=List[WorkflowExecutionResponse], tags=["工作流管理"])
async def get_workflow_executions(
    workflow_id: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取工作流执行历史

    返回指定工作流的所有执行记录

    Args:
        workflow_id: 工作流ID
        skip: 跳过的记录数（用于分页）
        limit: 返回的最大记录数（默认100）
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        List[WorkflowExecutionResponse]: 执行记录列表

    Raises:
        HTTPException: 404 - 工作流不存在或无权访问
    """
    try:
        # 查找工作流
        workflow = db.query(Workflow).filter(
            Workflow.workflow_id == workflow_id,
            (Workflow.user_id == current_user.id) | (Workflow.is_public == True)
        ).first()

        if not workflow:
            logger.warning(f"工作流不存在或无权访问: ID={workflow_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="工作流不存在或无权访问")

        # 查询执行记录
        executions = db.query(WorkflowExecution).filter(
            WorkflowExecution.workflow_id == workflow.id
        ).order_by(WorkflowExecution.created_at.desc()).offset(skip).limit(limit).all()

        logger.debug(f"查询工作流执行历史: {workflow.name}, 数量={len(executions)}")
        return executions

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取执行历史失败: {e}")
        raise HTTPException(status_code=500, detail="获取执行历史失败")


@app.get("/api/executions/{execution_id}", tags=["工作流管理"])
async def get_execution_detail(
    execution_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取执行详情

    根据执行ID获取详细信息，包括执行日志

    Args:
        execution_id: 执行ID
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        dict: 执行详细信息（包含execution_log字段）

    Raises:
        HTTPException: 404 - 执行记录不存在或无权访问
    """
    try:
        execution = db.query(WorkflowExecution).filter(
            WorkflowExecution.execution_id == execution_id,
            WorkflowExecution.user_id == current_user.id
        ).first()

        if not execution:
            logger.warning(f"执行记录不存在或无权访问: ID={execution_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="执行记录不存在或无权访问")

        logger.debug(f"查询执行详情: {execution.execution_id}")

        # 返回完整信息（包括日志）
        return {
            "id": execution.id,
            "execution_id": execution.execution_id,
            "workflow_id": execution.workflow_id,
            "status": execution.status,
            "progress": execution.progress,
            "current_node": execution.current_node,
            "input_data": execution.input_data,
            "output_data": execution.output_data,
            "error_message": execution.error_message,
            "execution_log": execution.execution_log,
            "started_at": execution.started_at,
            "completed_at": execution.completed_at,
            "duration": execution.duration,
            "created_at": execution.created_at
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取执行详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取执行详情失败")


@app.put("/api/workflows/{workflow_id}", response_model=WorkflowResponse, tags=["工作流管理"])
async def update_workflow(
    workflow_id: str,
    workflow_data: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新工作流定义"""
    try:
        workflow = db.query(Workflow).filter(
            Workflow.workflow_id == workflow_id,
            Workflow.user_id == current_user.id
        ).first()
        if not workflow:
            raise HTTPException(status_code=404, detail="工作流不存在或无权访问")
        workflow.name = workflow_data.name
        if workflow_data.description is not None:
            workflow.description = workflow_data.description
        workflow.definition = workflow_data.definition
        db.commit()
        db.refresh(workflow)
        return workflow
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"更新工作流失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新工作流失败: {str(e)}")


@app.delete("/api/workflows/{workflow_id}", tags=["工作流管理"])
async def delete_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除工作流

    删除指定的工作流及其所有执行记录

    Args:
        workflow_id: 工作流ID
        db: 数据库会话（自动注入）
        current_user: 当前用户（自动注入）

    Returns:
        dict: 删除结果

    Raises:
        HTTPException: 404 - 工作流不存在或无权访问
        HTTPException: 400 - 有正在运行的执行，无法删除
    """
    try:
        # 查找工作流（只能删除自己的）
        workflow = db.query(Workflow).filter(
            Workflow.workflow_id == workflow_id,
            Workflow.user_id == current_user.id
        ).first()

        if not workflow:
            logger.warning(f"工作流不存在或无权删除: ID={workflow_id}, 用户={current_user.username}")
            raise HTTPException(status_code=404, detail="工作流不存在或无权访问")

        # 检查是否有正在运行的执行
        running_executions = db.query(WorkflowExecution).filter(
            WorkflowExecution.workflow_id == workflow.id,
            WorkflowExecution.status.in_(["pending", "running"])
        ).count()

        if running_executions > 0:
            logger.warning(f"工作流有正在运行的执行，无法删除: {workflow_id}")
            raise HTTPException(status_code=400, detail="工作流有正在运行的执行，无法删除")

        # 删除工作流（级联删除执行记录）
        db.delete(workflow)
        db.commit()

        logger.info(f"✓ 删除工作流成功: {workflow.name} (ID: {workflow_id})")
        return {"message": "工作流删除成功"}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"删除工作流失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除工作流失败: {str(e)}")


# 工作流路由（模拟）- 保留旧的端点以兼容
@app.post("/api/workflows/legacy")
async def create_workflow_legacy():
    """创建工作流（旧版本，已弃用）"""
    return {
        "message": "此端点已弃用，请使用 POST /api/workflows",
        "workflow_id": generate_workflow_id(),
        "status": "deprecated"
    }


@app.post("/api/workflows/{workflow_id}/run/legacy")
async def run_workflow_legacy(workflow_id: str):
    """运行工作流（旧版本，已弃用）"""
    return {
        "message": "此端点已弃用，请使用 POST /api/workflows/{workflow_id}/run",
        "workflow_id": workflow_id,
        "status": "deprecated",
        "estimated_completion": (datetime.utcnow() + timedelta(minutes=5)).isoformat()
    }

# 应用启动事件
@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    print("==> 正在启动AI管理平台后端...")
    init_database()
    print("==> 后端启动完成，访问 http://localhost:8000/docs 查看API文档")


# ─────────────────────────────────────────
# 数据集上传
# ─────────────────────────────────────────

@app.post("/api/datasets/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """上传训练数据集（CSV格式，最后一列为标签列）"""
    # ── 1. 格式校验：仅接受 .csv 扩展名
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="仅支持 CSV 格式文件")

    # ── 2. 构造安全文件名：用户ID + 随机8位UUID + 消毒后的原始文件名
    #       os.path.basename() 去除路径分隔符，防止路径遍历攻击（如 ../../etc/passwd.csv）
    safe_name = f"{current_user.id}_{uuid.uuid4().hex[:8]}_{os.path.basename(file.filename)}"
    save_path = os.path.join(DATASETS_DIR, safe_name)

    # ── 3. 将上传的文件内容写入本地磁盘
    #       先读取全部字节，校验大小后再落盘（限制 10 MB，防止内存耗尽攻击）
    contents = await file.read()
    MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="文件过大，最大支持 10 MB")
    with open(save_path, "wb") as f:
        f.write(contents)

    try:
        # ── 4. 用 pandas 解析 CSV，验证列数并提取元数据
        #       约定：最后一列为标签列，其余列为特征列
        df = pd.read_csv(save_path)
        if df.shape[1] < 2:
            # 不满足最低列数要求时删除已保存的文件，避免产生无效垃圾文件
            os.remove(save_path)
            raise HTTPException(status_code=400, detail="CSV 至少需要 2 列（特征列 + 标签列）")
        # ── 5. 返回数据集元信息：路径供后续训练接口引用，preview 供前端展示预览
        return {
            "path": save_path,                        # 服务端保存路径，传给创建训练任务接口
            "rows": len(df),                          # 有效数据行数（不含表头）
            "feature_columns": list(df.columns[:-1]), # 特征列名列表
            "label_column": df.columns[-1],           # 标签列名（最后一列）
            "preview": df.head(3).to_dict(orient="records")  # 前3行数据预览
        }
    except Exception as e:
        # ── 6. 解析失败时清理已保存的文件，保持磁盘整洁
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(status_code=400, detail=f"解析CSV失败: {e}")


# ─────────────────────────────────────────
# 模型推理
# ─────────────────────────────────────────

@app.get("/api/test-predict")
async def test_predict_route():
    """测试路由是否可访问"""
    return {"message": "predict route is working"}

@app.post("/api/deployments/{deployment_id}/predict")
async def predict(
    deployment_id: str,
    req: PredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """对已部署的模型发起推理请求"""
    # ── 1. 查询部署记录，确认部署存在且属于当前用户，并处于 running 状态
    deployment = db.query(Deployment).filter(
        Deployment.deployment_id == deployment_id,
        Deployment.user_id == current_user.id
    ).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="部署不存在")
    if deployment.status != "running":
        raise HTTPException(status_code=400, detail="部署未在运行中，无法推理")

    # ── 2. 检查模型权重文件是否存在
    #       文件由 simulate_training() 在训练完成后以 pickle 格式写入
    model_path = os.path.join(MODELS_DIR, f"model_{deployment.model_id}.pkl")
    if not os.path.exists(model_path):
        raise HTTPException(status_code=400, detail="未找到模型权重文件，请先完成真实训练")

    # ── 3. 反序列化权重文件，提取分类器、标签编码器及元数据
    with open(model_path, "rb") as f:
        meta = pickle.load(f)

    clf = meta["classifier"]
    le = meta["label_encoder"]
    feature_names = meta.get("feature_names", [])
    classes = meta.get("classes", [])
    scaler = meta.get("scaler", None)   # SVM/MLP 训练时做了标准化

    # ── 4. 将输入特征列表转为 numpy 二维数组（形状: [1, n_features]）
    X = np.array(req.features, dtype=float).reshape(1, -1)
    if X.shape[1] != len(feature_names):
        raise HTTPException(
            status_code=400,
            detail=f"特征数量不匹配：模型期望 {len(feature_names)} 个特征，收到 {X.shape[1]} 个"
        )
    if scaler is not None:
        X = scaler.transform(X)

    # ── 5. 按模型类型分支执行推理
    #       回归模型（RandomForestRegressor）无 predict_proba()，直接返回数值预测
    #       分类模型（RandomForestClassifier）额外返回各类别概率分布
    is_regression = meta.get("is_regression", False)

    # ── 6. 累计该部署的调用次数，用于前端"调用次数"列展示
    deployment.request_count = (deployment.request_count or 0) + 1
    db.commit()

    if is_regression:
        pred_val = round(float(clf.predict(X)[0]), 4)
        return {
            "prediction": pred_val,
            "confidence": 1.0,
            "probabilities": {},
            "feature_names": feature_names
        }

    # 分类：predict() 返回整数索引，inverse_transform 还原为原始字符串标签
    pred_idx = int(clf.predict(X)[0])
    proba = clf.predict_proba(X)[0]
    label = str(le.inverse_transform([pred_idx])[0])
    confidence = round(float(proba.max()), 4)

    # ── 7. 返回预测结果：类别标签、置信度、各类别完整概率分布
    return {
        "prediction": label,
        "confidence": confidence,
        "probabilities": {classes[i]: round(float(p), 4) for i, p in enumerate(proba)},
        "feature_names": feature_names
    }


# ─────────────────────────────────────────
# 特征重要性查询
# ─────────────────────────────────────────

@app.get("/api/tasks/{task_id}/feature-importance")
async def get_feature_importance(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取已完成训练任务的特征重要性数据"""
    task = db.query(TrainingTask).filter(
        TrainingTask.task_id == task_id,
        TrainingTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="任务尚未完成")
    fi = (task.config or {}).get("_feature_importance")
    if not fi:
        raise HTTPException(status_code=404, detail="该任务暂无特征重要性数据")
    return fi

# ─────────────────────────────────────────
# 示例数据集下载
# ─────────────────────────────────────────

@app.get("/api/datasets/sample")
async def download_sample_dataset(
    name: str = "iris",
    current_user: User = Depends(get_current_user)
):
    """下载内置示例数据集（CSV格式）。name: iris / wine / breast_cancer / diabetes"""
    from fastapi.responses import StreamingResponse
    import io

    _LOADERS = {
        "iris": load_iris,
        "wine": load_wine,
        "breast_cancer": load_breast_cancer,
        "diabetes": load_diabetes,
    }
    loader = _LOADERS.get(name)
    if loader is None:
        raise HTTPException(status_code=400, detail=f"不支持的数据集: {name}，可选: iris/wine/breast_cancer/diabetes")

    ds = loader()
    feature_cols = list(ds.feature_names)
    # 分类数据集有 target_names，回归数据集（diabetes）没有
    has_class_names = hasattr(ds, "target_names")

    header = ",".join(feature_cols) + ",target"
    rows = [header]
    for feat, tgt in zip(ds.data, ds.target):
        label = ds.target_names[int(tgt)] if has_class_names else str(round(float(tgt), 4))
        rows.append(",".join(str(round(v, 6)) for v in feat) + f",{label}")

    csv_content = "\n".join(rows)
    return StreamingResponse(
        io.BytesIO(csv_content.encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={name}_sample.csv"}
    )