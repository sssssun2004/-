"""创建管理员用户的独立脚本"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import User
from datetime import datetime
from passlib.context import CryptContext

# 使用pbkdf2_sha256代替bcrypt以避免版本兼容问题
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

def create_admin():
    db = SessionLocal()
    try:
        # 检查是否已存在管理员
        existing_admin = db.query(User).filter(User.username == "admin").first()
        if existing_admin:
            print("管理员用户已存在")
            return

        # 创建管理员用户
        password = "admin123"
        hashed = pwd_context.hash(password)

        admin = User(
            username="admin",
            email="admin@ai-platform.com",
            hashed_password=hashed,
            full_name="Administrator",
            is_admin=True,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        db.add(admin)
        db.commit()
        print("管理员用户创建成功！")
        print("用户名: admin")
        print("密码: admin123")

    except Exception as e:
        print(f"创建管理员失败: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin()
