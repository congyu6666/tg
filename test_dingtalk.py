#!/usr/bin/env python3
"""
钉钉机器人测试脚本
用于验证钉钉配置是否正确
"""

import time
import hmac
import hashlib
import base64
import urllib.parse
import requests

# ==================== 修改这里的配置 ====================

DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN_HERE"
DINGTALK_SECRET = "SECxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# ======================================================


def generate_sign(secret: str) -> tuple:
    """生成钉钉签名"""
    timestamp = str(round(time.time() * 1000))
    secret_enc = secret.encode("utf-8")
    string_to_sign = f"{timestamp}\n{secret}"
    string_to_sign_enc = string_to_sign.encode("utf-8")
    hmac_code = hmac.new(
        secret_enc, string_to_sign_enc, digestmod=hashlib.sha256
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return timestamp, sign


def test_text_message():
    """测试发送文本消息"""
    print("正在测试文本消息发送...")

    try:
        timestamp, sign = generate_sign(DINGTALK_SECRET)
        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        data = {
            "msgtype": "text",
            "text": {
                "content": "【测试消息】\n这是来自TG监控Bot的测试消息\n时间: " + time.strftime("%Y-%m-%d %H:%M:%S")
            },
            "at": {
                "isAtAll": False
            }
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()

        if result.get("errcode") == 0:
            print("✅ 文本消息发送成功！")
            return True
        else:
            print(f"❌ 发送失败: {result}")
            return False

    except Exception as e:
        print(f"❌ 发送异常: {e}")
        return False


def test_markdown_message():
    """测试发送Markdown消息"""
    print("\n正在测试Markdown消息发送...")

    try:
        timestamp, sign = generate_sign(DINGTALK_SECRET)
        webhook = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"

        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": "TG监控测试",
                "text": """## 🚀 测试成功

**这是Markdown格式的测试消息**

- 支持**加粗**
- 支持*斜体*
- 支持[链接](https://www.dingtalk.com)

---

> 时间: """ + time.strftime("%Y-%m-%d %H:%M:%S")
            },
            "at": {
                "isAtAll": False
            }
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()

        if result.get("errcode") == 0:
            print("✅ Markdown消息发送成功！")
            return True
        else:
            print(f"❌ 发送失败: {result}")
            return False

    except Exception as e:
        print(f"❌ 发送异常: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("钉钉机器人连接测试")
    print("=" * 50)
    print()

    # 检查配置
    if "YOUR_TOKEN" in DINGTALK_WEBHOOK or "xxxx" in DINGTALK_SECRET:
        print("⚠️ 警告: 你还没有修改配置!")
        print("请编辑 test_dingtalk.py 文件，填入你的Webhook和密钥")
        print()
        input("按回车键退出...")
        exit(1)

    # 运行测试
    text_ok = test_text_message()
    markdown_ok = test_markdown_message()

    print()
    print("=" * 50)
    if text_ok and markdown_ok:
        print("✅ 所有测试通过！钉钉配置正确")
        print("你现在可以运行 tg_monitor_dingtalk.py 了")
    else:
        print("❌ 测试未通过，请检查:")
        print("1. Webhook地址是否正确")
        print("2. 加签密钥是否正确")
        print("3. 网络连接是否正常")
    print("=" * 50)

    input("\n按回车键退出...")
