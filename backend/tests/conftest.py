"""
pytest 配置文件 - 在导入 app 之前设置测试数据库
使用 StaticPool 确保所有连接共享同一个内存数据库
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# StaticPool 确保所有连接指向同一个内存数据库（必须在创建表之前设置）
SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建所有表
from app.models import Base, User
from passlib.context import CryptContext

Base.metadata.create_all(bind=engine)

# 初始化 admin 用户
_db = TestingSessionLocal()
_pwd = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
_db.add(User(
    username="admin",
    email="admin@test.com",
    hashed_password=_pwd.hash("admin123"),
    is_active=True,
    is_admin=True
))
_db.commit()
_db.close()

# 导入 app 并覆盖数据库依赖
from app.api import app
from app.database import get_db

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def cleanup_after_test():
    """每个测试后清理数据（保留 admin 用户）"""
    yield
    db = TestingSessionLocal()
    from app.models import AIModel, TrainingTask, Deployment, SystemMetrics, Workflow, WorkflowExecution
    try:
        db.query(WorkflowExecution).delete()
        db.query(Workflow).delete()
        db.query(Deployment).delete()
        db.query(TrainingTask).delete()
        db.query(AIModel).delete()
        db.query(SystemMetrics).delete()
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"清理测试数据失败: {e}")
    finally:
        db.close()
