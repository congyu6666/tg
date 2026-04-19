#!/usr/bin/env python3
"""
TG群组消息监控转发Bot - 多通道通知版
支持：TG私聊、邮件、钉钉/飞书Webhook
"""

import logging
import re
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    filters,
    ContextTypes,
)

# ==================== 配置区域 ====================

# Telegram Bot配置
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
SOURCE_GROUP_ID = -1001234567890  # 源群组ID

# 方案1: Telegram私聊通知 (推荐)
# 获取你的User ID: 给 @userinfobot 发送任意消息
YOUR_USER_ID = 123456789  # 替换为你的TG用户ID

# 方案2: 邮件通知
EMAIL_ENABLED = False
SMTP_SERVER = "smtp.gmail.com"  # 或其他SMTP服务器
SMTP_PORT = 587
SMTP_USERNAME = "your_email@gmail.com"
SMTP_PASSWORD = "your_app_password"  # 应用专用密码，不是登录密码
EMAIL_TO = "your_phone@carrier.com"  # 或普通邮箱

# 方案3: 钉钉机器人
DINGTALK_ENABLED = False
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=xxx"
DINGTALK_SECRET = "your_secret"  # 如果有加签

# 方案4: 飞书机器人
FEISHU_ENABLED = False
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"

# 方案5: Pushover
PUSHOVER_ENABLED = False
PUSHOVER_APP_TOKEN = "your_app_token"
PUSHOVER_USER_KEY = "your_user_key"

# 关键词过滤规则
KEYWORDS = ["优惠", "特价", "折扣", "免费", "限时", "促销"]
REGEX_PATTERNS = [r"\d+%\s* off", r"\$\d+\.?\d*", r"price.*\d+"]

# ==================== 日志配置 ====================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ==================== 通知发送模块 ====================

async def send_telegram_private(bot, user_id: int, message: str, parse_mode="HTML"):
    """发送Telegram私聊消息"""
    try:
        await bot.send_message(
            chat_id=user_id,
            text=message,
            parse_mode=parse_mode,
            disable_web_page_preview=False,
        )
        logger.info(f"TG私聊通知已发送给用户 {user_id}")
        return True
    except Exception as e:
        logger.error(f"TG私聊发送失败: {e}")
        return False


def send_email(subject: str, body: str) -> bool:
    """发送邮件通知"""
    if not EMAIL_ENABLED:
        return False

    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_USERNAME
        msg["To"] = EMAIL_TO
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)

        logger.info("邮件通知已发送")
        return True
    except Exception as e:
        logger.error(f"邮件发送失败: {e}")
        return False


def send_dingtalk(message: str) -> bool:
    """发送钉钉机器人消息"""
    if not DINGTALK_ENABLED:
        return False

    try:
        import time
        import hmac
        import hashlib
        import base64
        import urllib.parse

        timestamp = str(round(time.time() * 1000))
        secret_enc = DINGTALK_SECRET.encode("utf-8")
        string_to_sign = f"{timestamp}\n{DINGTALK_SECRET}"
        string_to_sign_enc = string_to_sign.encode("utf-8")
        hmac_code = hmac.new(
            secret_enc, string_to_sign_enc, digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))

        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        data = {
            "msgtype": "text",
            "text": {"content": message},
        }

        response = requests.post(webhook, json=data, timeout=10)
        if response.json().get("errcode") == 0:
            logger.info("钉钉通知已发送")
            return True
        else:
            logger.error(f"钉钉发送失败: {response.text}")
            return False
    except Exception as e:
        logger.error(f"钉钉发送失败: {e}")
        return False


def send_feishu(message: str) -> bool:
    """发送飞书机器人消息"""
    if not FEISHU_ENABLED:
        return False

    try:
        data = {
            "msg_type": "text",
            "content": {"text": message},
        }

        response = requests.post(FEISHU_WEBHOOK, json=data, timeout=10)
        if response.json().get("code") == 0:
            logger.info("飞书通知已发送")
            return True
        else:
            logger.error(f"飞书发送失败: {response.text}")
            return False
    except Exception as e:
        logger.error(f"飞书发送失败: {e}")
        return False


def send_pushover(title: str, message: str) -> bool:
    """发送Pushover推送"""
    if not PUSHOVER_ENABLED:
        return False

    try:
        data = {
            "token": PUSHOVER_APP_TOKEN,
            "user": PUSHOVER_USER_KEY,
            "title": title,
            "message": message,
            "priority": 1,  # 高优先级会发出声音
        }

        response = requests.post(
            "https://api.pushover.net/1/messages.json", data=data, timeout=10
        )
        if response.status_code == 200:
            logger.info("Pushover通知已发送")
            return True
        else:
            logger.error(f"Pushover发送失败: {response.text}")
            return False
    except Exception as e:
        logger.error(f"Pushover发送失败: {e}")
        return False


# ==================== 消息处理 ====================

def should_forward(message_text: str) -> bool:
    """判断消息是否应该被转发"""
    if not message_text:
        return False

    text_lower = message_text.lower()

    for keyword in KEYWORDS:
        if keyword.lower() in text_lower:
            return True

    for pattern in REGEX_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True

    return False


def format_notification(update: Update, platform: str = "telegram") -> str:
    """格式化通知消息，适配不同平台"""
    message = update.message
    sender = message.from_user
    sender_name = sender.full_name if sender else "Unknown"
    original_text = message.text or message.caption or "[媒体消息]"

    if platform == "telegram":
        return f"""
🚨 <b>关键词匹配提醒</b>

👤 <b>发送者:</b> {sender_name}
📍 <b>群组:</b> {message.chat.title or "Unknown"}

💬 <b>内容:</b>
<code>{original_text[:500]}</code>

⏰ {message.date.strftime('%H:%M:%S')}
"""
    elif platform == "plain":
        return f"""【关键词提醒】
发送者: {sender_name}
群组: {message.chat.title or "Unknown"}
内容: {original_text[:300]}
时间: {message.date.strftime('%Y-%m-%d %H:%M:%S')}
"""
    else:
        return original_text[:500]


async def send_all_notifications(bot, update: Update):
    """发送到所有启用的通知渠道"""
    message = update.message

    # 1. Telegram私聊 (最推荐)
    tg_msg = format_notification(update, "telegram")
    await send_telegram_private(bot, YOUR_USER_ID, tg_msg)

    # 2. 邮件
    email_subject = f"[TG监控] {message.chat.title or 'Unknown'} 新消息"
    email_body = format_notification(update, "plain")
    send_email(email_subject, email_body)

    # 3. 钉钉
    ding_msg = format_notification(update, "plain")
    send_dingtalk(ding_msg)

    # 4. 飞书
    feishu_msg = format_notification(update, "plain")
    send_feishu(feishu_msg)

    # 5. Pushover
    pushover_title = f"TG: {message.chat.title or 'Unknown'}"
    pushover_msg = format_notification(update, "plain")
    send_pushover(pushover_title, pushover_msg)


# ==================== 消息处理器 ====================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理所有消息"""
    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 获取消息文本
    message_text = message.text or message.caption or ""

    # 检查是否应该转发
    if should_forward(message_text):
        logger.info(f"匹配到关键词，正在发送通知...")
        await send_all_notifications(context.bot, update)


# ==================== 主程序 ====================

def main() -> None:
    """启动Bot"""
    application = Application.builder().token(BOT_TOKEN).build()

    # 监听所有类型的消息
    application.add_handler(
        MessageHandler(
            filters.ALL & filters.Chat(chat_id=SOURCE_GROUP_ID),
            handle_message,
        )
    )

    logger.info("=" * 50)
    logger.info("Bot已启动")
    logger.info(f"源群组: {SOURCE_GROUP_ID}")
    logger.info(f"TG私聊: {'已启用' if YOUR_USER_ID else '未配置'}")
    logger.info(f"邮件通知: {'已启用' if EMAIL_ENABLED else '未启用'}")
    logger.info(f"钉钉通知: {'已启用' if DINGTALK_ENABLED else '未启用'}")
    logger.info(f"飞书通知: {'已启用' if FEISHU_ENABLED else '未启用'}")
    logger.info(f"Pushover: {'已启用' if PUSHOVER_ENABLED else '未启用'}")
    logger.info("=" * 50)

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
