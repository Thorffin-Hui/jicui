# coding=utf-8
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text

# ==============================================================================
# 1. 配置信息 - 请将以下占位符替换为你的实际信息
# ==============================================================================

# 数据库连接URL
# 格式为: postgresql://<用户名>:<密码>@<主机名>:<端口>/<数据库名>
# 示例: "postgresql://myuser:mypassword@localhost:5432/mydatabase"
# 推荐做法是使用环境变量来存储敏感信息，例如在命令行中运行:
# set DB_URL="postgresql://myuser:mypassword@localhost:5432/mydatabase"
DB_URL = os.environ.get("DB_URL", 'postgresql://postgres:asdf@localhost:5432/app')

# 邮件发送者配置
# 请替换为你的邮件地址和密码。如果使用 QQ、163 等邮箱，密码通常是授权码。
EMAIL_SENDER = os.environ.get("EMAIL_SENDER", "3175467425@qq.com")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "hfcgbcedjemddgga")
# 邮件服务器地址和端口
# 常见的SMTP服务器: 'smtp.qq.com', 'smtp.163.com', 'smtp.gmail.com'
# SSL端口通常为465，TLS端口通常为587
EMAIL_SERVER = os.environ.get("EMAIL_SERVER", "smtp.qq.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 465)) 

# 提醒邮件的收件人列表。可以包含多个地址。
RECIPIENTS = ["wangluyao@thcx47.wecom.work", "3175467425@qq.com"]
# 邮件主题
EMAIL_SUBJECT = "证书到期提醒"

# ==============================================================================
# 2. 数据库连接和查询逻辑
# ==============================================================================

# 创建数据库引擎。如果配置有误，程序将无法连接并退出。
try:
    engine = create_engine(DB_URL)
except Exception as e:
    print(f"数据库引擎创建失败，请检查DB_URL配置: {e}")
    engine = None

def get_expiring_certificates(days_until_expiry):
    """
    根据到期天数从数据库中查询证书。
    这个函数使用 SQLAlchemy 的 SQL 表达式语言，可以有效防止 SQL 注入。
    
    :param days_until_expiry: 到期前天数（30, 15, 7）。
    :return: 一个包含符合条件证书信息的字典列表。
    """
    if not engine:
        return []

    try:
        with engine.connect() as connection:
            if days_until_expiry > 7:
                # 精确匹配到期日期（30天和15天）的证书。
                # 注意：这里已将列名 'certificate_base_info_id' 修改为 'id'。
                sql_query = text(
                    """
                    SELECT id, traceability_expiry 
                    FROM certificate_basic_info 
                    WHERE traceability_expiry = (CURRENT_DATE + INTERVAL :days_until_expiry_str);
                    """
                )
                # 当有参数时，传递参数字典
                result = connection.execute(sql_query, {'days_until_expiry_str': f'{days_until_expiry} days'})
            else:
                # 模糊匹配7天内到期的证书。
                # 注意：这里已将列名 'certificate_base_info_id' 修改为 'id'。
                sql_query = text(
                    """
                    SELECT id, traceability_expiry 
                    FROM certificate_basic_info 
                    WHERE traceability_expiry BETWEEN CURRENT_DATE AND (CURRENT_DATE + INTERVAL '7 days');
                    """
                )
                # 当没有参数时，直接执行查询
                result = connection.execute(sql_query)
            
            # 将查询结果转换为字典列表，方便后续处理
            return [dict(row) for row in result.mappings()]
    except Exception as e:
        print(f"数据库查询失败，请检查SQL和数据库连接: {e}")
        return []

# ==============================================================================
# 3. 邮件发送逻辑
# ==============================================================================

def send_email(recipients, subject, body):
    """
    使用配置的SMTP服务器发送邮件。
    
    :param recipients: 收件人列表。
    :param subject: 邮件主题。
    :param body: 邮件正文。
    :return: 布尔值，表示邮件是否发送成功。
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_SENDER
        msg['To'] = ", ".join(recipients)
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))

        # 使用 SSL/TLS 加密连接邮件服务器
        with smtplib.SMTP_SSL(EMAIL_SERVER, EMAIL_PORT) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, recipients, msg.as_string())
        print("邮件发送成功！")
        return True
    except Exception as e:
        print(f"邮件发送失败，请检查邮箱配置和授权码: {e}")
        return False

# ==============================================================================
# 4. 主程序入口
# ==============================================================================

def main():
    """
    主程序，协调数据库查询和邮件发送。
    """
    print("开始运行证书到期提醒脚本...")
    
    # 定义提醒规则：到期前30天、15天、和7天内。
    # 脚本会按顺序检查这些规则。
    days_to_check = [30, 15, 7]
    
    for days in days_to_check:
        certificates = get_expiring_certificates(days)
        if certificates:
            print(f"找到 {len(certificates)} 个在 {days} 天或更短时间内到期的证书。")
            for cert in certificates:
                # 邮件正文中使用的证书ID已修改为 'id'
                cert_id = cert['id']
                expiry_date = cert['traceability_expiry'].strftime('%Y-%m-%d')
                
                # 构造邮件正文，使用 f-string 格式化，方便插入变量
                email_body = (
                    f"找到 {len(certificates)} 个在 {days} 天或更短时间内到期的证书。"
                    f"尊敬的用户:\n\n"
                    f"您的溯源即将到期。\n"
                    f"到期日期为: {expiry_date}\n\n"
                    f"请尽快处理续期事宜。\n\n"
                    f"此为系统自动发送邮件，请勿回复。\n"
                )
                
                # 调用邮件发送函数
                send_email(RECIPIENTS, EMAIL_SUBJECT, email_body)
    
    print("脚本运行完成。")

# 当脚本作为独立程序运行时，执行 main() 函数
if __name__ == "__main__":
    main()
