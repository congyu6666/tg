#!/usr/bin/env python3
"""
TG群组消息监控转发Bot - 钉钉通知版
功能：监听源群组消息，按条件过滤后发送到钉钉群
"""

import logging
import re
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    filters,
    ContextTypes,
)

# ==================== 配置区域 - 必须修改 ====================

# 1. Telegram Bot Token (从 @BotFather 获取)
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# 2. 源群组ID (要监控的群组)
SOURCE_GROUP_ID = -1001234567890  # 替换为实际的群组ID

# 3. 钉钉机器人配置
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN_HERE"
DINGTALK_SECRET = "SECxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 加签密钥，群机器人设置里获取

# ==================== 消息过滤规则配置 ====================

# 关键词过滤 (消息包含任一关键词即触发)
KEYWORDS = [
    "优惠",
    "特价",
    "折扣",
    "免费",
    "限时",
    "促销",
    "秒杀",
    "立减",
    "满减",
    "包邮",
]

# 正则表达式过滤 (更复杂的匹配规则)
REGEX_PATTERNS = [
    r"\d+%\s* off",           # 匹配 "50% off"
    r"\d+\.?\d*\s*折",        # 匹配 "5折" "8.5折"
    r"满\d+.*减\d+",          # 匹配 "满100减20"
    r"\$\d+\.?\d*",           # 匹配 "$99.99"
    r"¥\d+\.?\d*",            # 匹配 "¥99.99"
    r"price.*\d+",            # 匹配 "price: 100"
]

# 是否监控图片/视频的文字说明
MONITOR_MEDIA_CAPTION = True

# 是否@所有人 (True会在消息中@所有人)
AT_ALL = False

# ==================== 日志配置 ====================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ==================== 钉钉发送模块 ====================

def generate_dingtalk_sign(secret: str) -> tuple:
    """
    生成钉钉机器人签名
    返回: (timestamp, sign)
    """
    timestamp = str(round(time.time() * 1000))
    secret_enc = secret.encode("utf-8")
    string_to_sign = f"{timestamp}\n{secret}"
    string_to_sign_enc = string_to_sign.encode("utf-8")
    hmac_code = hmac.new(
        secret_enc, string_to_sign_enc, digestmod=hashlib.sha256
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return timestamp, sign


def send_dingtalk_text(content: str, at_all: bool = False) -> bool:
    """
    发送钉钉文本消息
    """
    try:
        # 生成签名
        timestamp, sign = generate_dingtalk_sign(DINGTALK_SECRET)

        # 构造带签名的Webhook URL
        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        # 构造消息体
        data = {
            "msgtype": "text",
            "text": {
                "content": content
            },
            "at": {
                "isAtAll": at_all
            }
        }

        # 发送请求
        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()

        if result.get("errcode") == 0:
            logger.info("钉钉消息发送成功")
            return True
        else:
            logger.error(f"钉钉发送失败: {result}")
            return False

    except Exception as e:
        logger.error(f"钉钉发送异常: {e}")
        return False


def send_dingtalk_markdown(title: str, content: str, at_all: bool = False) -> bool:
    """
    发送钉钉Markdown消息 (格式更丰富)
    """
    try:
        timestamp, sign = generate_dingtalk_sign(DINGTALK_SECRET)
        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": content
            },
            "at": {
                "isAtAll": at_all
            }
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()

        if result.get("errcode") == 0:
            logger.info("钉钉Markdown消息发送成功")
            return True
        else:
            logger.error(f"钉钉发送失败: {result}")
            return False

    except Exception as e:
        logger.error(f"钉钉发送异常: {e}")
        return False


def send_dingtalk_link(title: str, text: str, message_url: str, pic_url: str = "") -> bool:
    """
    发送钉钉链接卡片
    """
    try:
        timestamp, sign = generate_dingtalk_sign(DINGTALK_SECRET)
        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        data = {
            "msgtype": "link",
            "link": {
                "title": title,
                "text": text,
                "messageUrl": message_url,
                "picUrl": pic_url
            }
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()

        if result.get("errcode") == 0:
            logger.info("钉钉链接卡片发送成功")
            return True
        else:
            logger.error(f"钉钉发送失败: {result}")
            return False

    except Exception as e:
        logger.error(f"钉钉发送异常: {e}")
        return False


# ==================== 消息过滤逻辑 ====================

def should_notify(message_text: str) -> tuple:
    """
    判断消息是否应该通知
    返回: (是否通知, 匹配原因)
    """
    if not message_text:
        return False, ""

    text_lower = message_text.lower()

    # 检查关键词
    for keyword in KEYWORDS:
        if keyword.lower() in text_lower:
            return True, f"关键词匹配: {keyword}"

    # 检查正则表达式
    for pattern in REGEX_PATTERNS:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            return True, f"正则匹配: {match.group()}"

    return False, ""


def format_dingtalk_message(update: Update, match_reason: str) -> dict:
    """
    格式化钉钉消息
    返回: {"type": "text"|"markdown", "content": ...}
    """
    message = update.message
    sender = message.from_user
    chat = message.chat

    # 获取发送者信息
    sender_name = sender.full_name if sender else "未知用户"
    sender_username = f"(@{sender.username})" if sender and sender.username else ""

    # 获取消息内容
    if message.text:
        content = message.text
        msg_type = "文本"
    elif message.caption:
        content = message.caption
        msg_type = "媒体说明"
    else:
        content = "[图片/视频/文件]"
        msg_type = "媒体"

    # 截断过长内容
    if len(content) > 500:
        content = content[:500] + "..."

    # 获取群组信息
    chat_title = chat.title or "未知群组"

    # 格式化时间
    time_str = message.date.strftime("%Y-%m-%d %H:%M:%S")

    # 构造Markdown格式消息 (更美观)
    markdown_text = f"""## 🚨 TG监控提醒

**匹配原因:** {match_reason}

---

**👤 发送者:** {sender_name} {sender_username}

**📍 来源群组:** {chat_title}

**📎 消息类型:** {msg_type}

**⏰ 时间:** {time_str}

---

**💬 消息内容:**

{content}
"""

    # 构造纯文本格式 (备用)
    plain_text = f"""【TG监控提醒】
匹配原因: {match_reason}
发送者: {sender_name} {sender_username}
来源群组: {chat_title}
消息类型: {msg_type}
时间: {time_str}

消息内容:
{content}
"""

    return {
        "type": "markdown",
        "title": f"TG监控: {chat_title}",
        "markdown_content": markdown_text,
        "plain_content": plain_text,
    }


# ==================== 消息处理器 ====================

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理文本消息"""
    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 检查是否应该通知
    should_send, reason = should_notify(message.text)

    if should_send:
        logger.info(f"关键词匹配: {reason}")
        logger.info(f"准备发送到钉钉: {message.text[:50]}...")

        # 格式化消息
        msg_data = format_dingtalk_message(update, reason)

        # 发送Markdown消息
        success = send_dingtalk_markdown(
            title=msg_data["title"],
            content=msg_data["markdown_content"],
            at_all=AT_ALL
        )

        # 如果Markdown发送失败，尝试纯文本
        if not success:
            send_dingtalk_text(msg_data["plain_content"], at_all=AT_ALL)


async def handle_media_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理媒体消息（图片、视频等）"""
    if not MONITOR_MEDIA_CAPTION:
        return

    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 获取媒体说明文字
    caption = message.caption or ""

    # 检查是否应该通知
    should_send, reason = should_notify(caption)

    if should_send:
        logger.info(f"媒体消息匹配: {reason}")

        # 格式化消息
        msg_data = format_dingtalk_message(update, reason)

        # 添加媒体类型信息
        media_type = "未知"
        if message.photo:
            media_type = "图片"
        elif message.video:
            media_type = "视频"
        elif message.document:
            media_type = "文件"
        elif message.audio:
            media_type = "音频"

        msg_data["markdown_content"] += f"\n\n**📎 媒体类型:** {media_type}"
        msg_data["plain_content"] += f"\n媒体类型: {media_type}"

        # 发送消息
        success = send_dingtalk_markdown(
            title=msg_data["title"],
            content=msg_data["markdown_content"],
            at_all=AT_ALL
        )

        if not success:
            send_dingtalk_text(msg_data["plain_content"], at_all=AT_ALL)


# ==================== 主程序 ====================

def main() -> None:
    """启动Bot"""
    logger.info("=" * 60)
    logger.info("TG监控Bot - 钉钉通知版")
    logger.info("=" * 60)
    logger.info(f"源群组ID: {SOURCE_GROUP_ID}")
    logger.info(f"钉钉Webhook: {DINGTALK_WEBHOOK[:50]}...")
    logger.info(f"监控关键词: {KEYWORDS}")
    logger.info(f"@所有人: {AT_ALL}")
    logger.info("=" * 60)
    logger.info("Bot启动中...")

    # 创建应用
    application = Application.builder().token(BOT_TOKEN).build()

    # 添加消息处理器
    # 1. 文本消息
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Chat(chat_id=SOURCE_GROUP_ID),
            handle_text_message,
        )
    )

    # 2. 媒体消息 (图片、视频等带说明的)
    if MONITOR_MEDIA_CAPTION:
        application.add_handler(
            MessageHandler(
                (filters.PHOTO | filters.VIDEO | filters.Document.ALL)
                & filters.Chat(chat_id=SOURCE_GROUP_ID),
                handle_media_message,
            )
        )

    logger.info("开始监听消息...")

    # 运行Bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
