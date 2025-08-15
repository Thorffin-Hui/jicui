# coding=utf-8
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
import logging

# 配置日志记录器
# 定义日志的格式，包括时间、日志级别和消息
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    filename='send_reminders.log', # 这一行是关键
    filemode='a', # 'a' 表示追加模式，不会覆盖之前的文件内容
    encoding='utf-8'
)

# ... main 函数及其他代码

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

# 提醒邮件的收件人列表。可以包含多个地址。

def get_all_user_emails():
    """
    查询 PostgreSQL 数据库中 'user' 表的所有 email 属性。

    :return: 包含所有邮箱地址的列表。如果查询失败则返回空列表。
    """
    # 检查引擎是否已定义
    if not engine:
        print("错误: 数据库引擎未初始化。")
        return []

    try:
        # 使用 with 语句自动管理数据库连接的打开和关闭
        with engine.connect() as connection:
            # 使用 text() 创建一个可防止 SQL 注入的文本 SQL 表达式
            # 注意: 'user' 在一些数据库中是保留关键字，这里使用双引号来避免冲突
            sql_query = text("SELECT email FROM \"user\"")
            
            # 执行查询
            result = connection.execute(sql_query)
            
            # 从查询结果中提取所有 email 地址
            # result.scalars() 返回一个迭代器，其中包含每行的第一个值
            emails = list(result.scalars())
            return emails

    except Exception as e:
        print(f"数据库查询失败: {e}")
        return []

# 调用函数并将其结果写入 RECIPIENTS 列表
RECIPIENTS = get_all_user_emails()

# 打印结果进行验证
print(f"收件人列表已更新: {RECIPIENTS}")


def get_expiring_certificates(days_until_expiry):
    """
    根据到期天数从数据库中查询证书及其关联的设备管理编号。
    
    :param days_until_expiry: 到期前天数（30, 15, 7）。
    :return: 一个包含符合条件证书和设备管理编号信息的字典列表。
    """
    if not engine:
        return []

    try:
        with engine.connect() as connection:
            if days_until_expiry > 7:
                sql_query = text(
                    """
                    SELECT cbi.id, cbi.traceability_expiry, d.management_number
                    FROM certificate_basic_info AS cbi
                    JOIN device AS d ON cbi.device_id = d.id
                    WHERE cbi.traceability_expiry = (CURRENT_DATE + INTERVAL :days_until_expiry_str);
                    """
                )
                result = connection.execute(sql_query, {'days_until_expiry_str': f'{days_until_expiry} days'})
            else:
                sql_query = text(
                    """
                    SELECT cbi.id, cbi.traceability_expiry, d.management_number
                    FROM certificate_basic_info AS cbi
                    JOIN device AS d ON cbi.device_id = d.id
                    WHERE cbi.traceability_expiry BETWEEN CURRENT_DATE AND (CURRENT_DATE + INTERVAL '7 days');
                    """
                )
                result = connection.execute(sql_query)
            
            # 将查询结果转换为字典列表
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
    logging.info("开始运行证书到期提醒脚本...")

    days_to_check = [30, 15, 7]

    for days in days_to_check:
        try:
            certificates = get_expiring_certificates(days)
            if certificates:
                logging.info(f"找到 {len(certificates)} 个在 {days} 天或更短时间内到期的证书。")
                for cert in certificates:
                    management_number = cert['management_number']
                    expiry_date = cert['traceability_expiry'].strftime('%Y-%m-%d')
                    
                    email_body = (
                        f"尊敬的用户:\n\n"
                        f"您的管理编号为{management_number}溯源即将到期。\n"
                        f"到期日期为: {expiry_date}\n\n"
                        f"请尽快处理续期事宜。\n\n"
                        f"此为系统自动发送邮件，请勿回复。\n"
                    )
                    
                    send_email(RECIPIENTS, EMAIL_SUBJECT, email_body)
                    # 记录成功发送的邮件
                    logging.info(f"已为管理编号 {management_number} 的证书发送提醒邮件。")
            else:
                logging.info(f"未找到在 {days} 天内到期的证书。")

        except Exception as e:
            # 捕获并记录可能出现的错误
            logging.error(f"处理 {days} 天内到期证书时发生错误: {e}")
            # 打印完整的错误堆栈信息
            logging.exception("完整的错误堆栈如下:")

    logging.info("脚本运行完成。")

# 当脚本作为独立程序运行时，执行 main() 函数
if __name__ == "__main__":
    main()
