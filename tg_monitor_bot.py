#!/usr/bin/env python3
"""
TG群组消息监控转发Bot
功能：监听源群组消息，按条件过滤后转发到目标群组
"""

import logging
import re
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    filters,
    ContextTypes,
)

# ==================== 配置区域 ====================

# 你的Bot Token (从 @BotFather 获取)
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# 源群组ID (要监控的群组)
SOURCE_GROUP_ID = -1001234567890  # 替换为实际的群组ID

# 目标群组ID (要转发到的群组)
TARGET_GROUP_ID = -1009876543210  # 替换为实际的群组ID

# 关键词过滤规则 (满足任一条件即转发)
KEYWORDS = [
    "优惠",
    "特价",
    "折扣",
    "免费",
    "限时",
    "促销",
]

# 正则表达式规则 (更复杂的匹配)
REGEX_PATTERNS = [
    r"\d+%\s* off",           # 匹配 "50% off"
    r"\$\d+\.?\d*",           # 匹配 "$99.99"
    r"price.*\d+",            # 匹配 "price: 100"
]

# 是否转发所有图片/视频
FORWARD_MEDIA = True

# 是否转发包含链接的消息
FORWARD_LINKS = True

# ==================== 日志配置 ====================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ==================== 消息过滤逻辑 ====================

def should_forward(message_text: str) -> bool:
    """
    判断消息是否应该被转发
    根据关键词、正则表达式等规则判断
    """
    if not message_text:
        return False

    text_lower = message_text.lower()

    # 检查关键词
    for keyword in KEYWORDS:
        if keyword.lower() in text_lower:
            logger.info(f"关键词匹配: '{keyword}'")
            return True

    # 检查正则表达式
    for pattern in REGEX_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.info(f"正则匹配: '{pattern}'")
            return True

    return False


def format_forward_message(update: Update) -> str:
    """格式化转发消息，添加来源信息"""
    message = update.message
    sender = message.from_user

    # 获取发送者名称
    sender_name = sender.full_name if sender else "Unknown"
    sender_username = f"@{sender.username}" if sender and sender.username else ""

    # 原始消息内容
    original_text = message.text or message.caption or "[无文本内容]"

    # 格式化消息
    formatted = f"""
📢 <b>新消息提醒</b>

👤 <b>发送者:</b> {sender_name} {sender_username}
📍 <b>来源群组:</b> {message.chat.title or "Unknown"}

💬 <b>消息内容:</b>
{original_text}

⏰ <b>时间:</b> {message.date.strftime('%Y-%m-%d %H:%M:%S')}
"""
    return formatted


# ==================== 消息处理器 ====================

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理文本消息"""
    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 检查是否应该转发
    if should_forward(message.text):
        try:
            formatted_msg = format_forward_message(update)

            # 发送到目标群组
            await context.bot.send_message(
                chat_id=TARGET_GROUP_ID,
                text=formatted_msg,
                parse_mode="HTML",
                disable_web_page_preview=False,
            )
            logger.info(f"已转发消息: {message.text[:50]}...")

        except Exception as e:
            logger.error(f"转发消息失败: {e}")


async def handle_media_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理媒体消息（图片、视频等）"""
    if not FORWARD_MEDIA:
        return

    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 检查媒体说明文字是否匹配
    caption = message.caption or ""
    if should_forward(caption):
        try:
            formatted_msg = format_forward_message(update)

            # 如果有图片，发送图片+说明
            if message.photo:
                photo = message.photo[-1]  # 获取最高清晰度
                await context.bot.send_photo(
                    chat_id=TARGET_GROUP_ID,
                    photo=photo.file_id,
                    caption=formatted_msg,
                    parse_mode="HTML",
                )
            # 如果有视频，发送视频+说明
            elif message.video:
                await context.bot.send_video(
                    chat_id=TARGET_GROUP_ID,
                    video=message.video.file_id,
                    caption=formatted_msg,
                    parse_mode="HTML",
                )
            else:
                # 其他媒体类型，只发送文字说明
                await context.bot.send_message(
                    chat_id=TARGET_GROUP_ID,
                    text=formatted_msg,
                    parse_mode="HTML",
                )

            logger.info(f"已转发媒体消息")

        except Exception as e:
            logger.error(f"转发媒体消息失败: {e}")


async def handle_link_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理包含链接的消息"""
    if not FORWARD_LINKS:
        return

    message = update.message

    # 只处理指定群组的消息
    if message.chat_id != SOURCE_GROUP_ID:
        return

    # 检查是否包含链接
    entities = message.entities or []
    has_link = any(e.type in ["url", "text_link"] for e in entities)

    if has_link and should_forward(message.text):
        try:
            formatted_msg = format_forward_message(update)

            await context.bot.send_message(
                chat_id=TARGET_GROUP_ID,
                text=formatted_msg,
                parse_mode="HTML",
                disable_web_page_preview=False,
            )
            logger.info(f"已转发链接消息")

        except Exception as e:
            logger.error(f"转发链接消息失败: {e}")


# ==================== 主程序 ====================

def main() -> None:
    """启动Bot"""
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

    # 2. 媒体消息
    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.VIDEO & filters.Chat(chat_id=SOURCE_GROUP_ID),
            handle_media_message,
        )
    )

    # 3. 链接消息
    application.add_handler(
        MessageHandler(
            filters.Entity("url") & filters.Chat(chat_id=SOURCE_GROUP_ID),
            handle_link_message,
        )
    )

    logger.info("Bot已启动，正在监听消息...")
    logger.info(f"源群组: {SOURCE_GROUP_ID}")
    logger.info(f"目标群组: {TARGET_GROUP_ID}")

    # 运行Bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
