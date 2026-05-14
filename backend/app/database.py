"""
数据库配置模块
负责数据库连接、会话管理和初始化

支持两种部署模式：
  - 本地开发模式：使用 SQLite（无需额外服务）
  - 分布式生产模式：使用 PostgreSQL（支持多实例并发读写）

通过环境变量 DATABASE_URL 切换：
  SQLite:     sqlite:///./data/ai_platform.db
  PostgreSQL: postgresql://user:password@db:5432/neuralflow
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
import logging
from dotenv import load_dotenv

load_dotenv()

# 配置日志系统
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 从环境变量读取数据库连接URL
# 默认使用 SQLite（本地开发），生产环境通过环境变量切换为 PostgreSQL
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/ai_platform.db")

IS_SQLITE = DATABASE_URL.startswith("sqlite")
IS_POSTGRES = DATABASE_URL.startswith("postgresql")

if IS_SQLITE:
    # SQLite 模式：本地开发，创建数据目录
    os.makedirs("data", exist_ok=True)
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},  # SQLite多线程访问
        echo=False
    )
    logger.info("数据库模式: SQLite（本地开发模式）")
else:
    # PostgreSQL 模式：分布式生产部署
    # connection_args 使用连接池支持多实例并发
    engine = create_engine(
        DATABASE_URL,
        pool_size=10,           # 连接池大小，支持多 Worker 并发
        max_overflow=20,        # 超出 pool_size 时最多额外创建的连接数
        pool_pre_ping=True,     # 每次从连接池取连接前检测连接有效性
        echo=False
    )
    logger.info("数据库模式: PostgreSQL（分布式生产模式）")
logger.info(f"数据库引擎已创建: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")

# 创建会话工厂
# SessionLocal是一个类，每次调用时创建一个新的数据库会话
# autocommit=False: 需要手动提交事务
# autoflush=False: 不自动刷新到数据库
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建ORM基类
# 所有数据库模型都将继承这个基类
Base = declarative_base()

# 依赖函数：获取数据库会话
# 这个函数用于FastAPI的依赖注入系统
# 每个请求会创建一个新的数据库会话，请求结束后自动关闭
def get_db():
    """
    获取数据库会话的生成器函数

    使用方法：
        @app.get("/items")
        def read_items(db: Session = Depends(get_db)):
            return db.query(Item).all()

    Yields:
        Session: 数据库会话对象
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        logger.debug("数据库会话已关闭")

def init_database():
    """
    初始化数据库

    功能：
    1. 创建所有数据库表（如果不存在）
    2. 创建默认管理员账户（如果不存在）

    注意：
    - 此函数应该在应用启动时调用一次
    - 如果表已存在，不会重复创建
    - 如果管理员已存在，不会重复创建
    """
    try:
        # 创建所有表
        # Base.metadata.create_all会检查所有继承自Base的模型类
        # 并在数据库中创建对应的表（如果不存在）
        Base.metadata.create_all(bind=engine)
        logger.info("✓ 数据库表结构初始化完成")
    except Exception as e:
        logger.error(f"✗ 数据库表创建失败: {e}")
        raise

    # 创建默认管理员用户
    db = SessionLocal()
    try:
        from app.models import User
        from app.api import get_password_hash

        # 检查是否已存在管理员账户
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            # 创建默认管理员
            admin_user = User(
                username="admin",
                email="admin@ai-platform.com",
                hashed_password=get_password_hash("admin123"),
                full_name="系统管理员",
                is_admin=True,
                is_active=True
            )
            db.add(admin_user)
            db.commit()
            logger.info("✓ 默认管理员账户已创建")
            logger.info("  用户名: admin")
            logger.info("  密码: admin123")
            logger.warning("  ⚠ 生产环境请立即修改默认密码！")
        else:
            logger.info("✓ 管理员账户已存在，跳过创建")

    except Exception as e:
        logger.error(f"✗ 创建管理员账户失败: {e}")
        db.rollback()
        # 不抛出异常，允许应用继续运行
    finally:
        db.close()
        logger.info("数据库初始化流程完成")