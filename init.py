import os
from werkzeug.security import generate_password_hash
# 确保你的 app.py 中定义了 app, db 和 User 模型
from app import app, db, User

def init():
    """
    检查并创建管理员用户。
    """
    # 确保在应用上下文中执行数据库操作
    with app.app_context():
        # 如果表不存在，则创建所有数据库表
        db.create_all()
        
        # 创建一个管理员
        ADMIN_USERNAME = "admin"
        # 强烈建议将此处的密码修改为一个复杂的、安全的密码
        ADMIN_PASSWORD = "asdf"
        ADMIN_EMAIL = "admin@example.com"  # 确保这个邮箱唯一

        # 检查是否已存在管理员用户
        admin_user = User.query.filter_by(username=ADMIN_USERNAME).first()

        if admin_user:
            print(f"管理员用户 '{ADMIN_USERNAME}' 已存在。")
            return

        # 创建一个新的管理员用户
        # 使用 generate_password_hash 存储安全密码。
        # 注意：即使同一个密码，每次哈希结果都不同，这是为了安全而“加盐”。
        # 稍后在登录时，需要用 check_password_hash 进行验证。
        hashed_password = generate_password_hash(ADMIN_PASSWORD, method='pbkdf2:sha256')
        
        new_admin = User(
            username=ADMIN_USERNAME,
            password=hashed_password,
            email=ADMIN_EMAIL,
            department="test",
            is_admin=True
        )

        db.session.add(new_admin)
        db.session.commit()
        print(f"管理员用户 '{ADMIN_USERNAME}' 创建成功。")

# run init
init()