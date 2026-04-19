# 钉钉机器人配置完整指南

## 第一步：创建钉钉群机器人

### 1. 创建或选择钉钉群
- 打开钉钉，进入你要接收通知的群
- 必须是群主或管理员才能添加机器人

### 2. 添加机器人
1. 点击群右上角的 **"群设置"** (齿轮图标)
2. 找到 **"智能群助手"** → **"添加机器人"**
3. 点击 **"添加机器人"** → 选择 **"自定义"** (通过Webhook接入自定义服务)
4. 点击 **"添加"**

### 3. 配置机器人
1. **机器人名字**: 例如 "TG监控Bot"
2. **添加到群组**: 选择当前群
3. **安全设置**: 选择 **"加签"** (推荐)
4. 点击 **"完成"**

### 4. 保存关键信息
创建完成后，会显示以下信息，**务必保存**:

```
Webhook: https://oapi.dingtalk.com/robot/send?access_token=xxxxxxxxxx

加签密钥: SECxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**⚠️ 注意**: Webhook地址和密钥只显示一次，请立即复制保存！

---

## 第二步：配置代码

编辑 `tg_monitor_dingtalk.py` 文件，修改以下配置：

### 1. Bot Token
```python
BOT_TOKEN = "123456789:ABCdefGHIjklMNOpqrsTUVwxyz"  # 从 @BotFather 获取
```

### 2. 源群组ID
```python
SOURCE_GROUP_ID = -1001234567890  # 要监控的TG群组ID
```

**获取群组ID方法**:
1. 将Bot添加到要监控的群组
2. 在群组中发送任意消息
3. 访问: `https://api.telegram.org/bot<你的Token>/getUpdates`
4. 查找 `"chat":{"id":-100xxxxxxxxx`

### 3. 钉钉配置
```python
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=xxxxxxxxxx"
DINGTALK_SECRET = "SECxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

---

## 第三步：自定义监控规则

### 关键词配置
```python
KEYWORDS = [
    "优惠",
    "特价",
    "折扣",
    "免费",
    "限时",
    "促销",
    # 添加你想监控的词
]
```

### 正则表达式配置
```python
REGEX_PATTERNS = [
    r"\d+%\s* off",      # 匹配 "50% off"
    r"\d+\.?\d*\s*折",   # 匹配 "5折" "8.5折"
    r"满\d+.*减\d+",     # 匹配 "满100减20"
    r"¥\d+\.?\d*",       # 匹配价格 "¥99.99"
]
```

---

## 第四步：运行测试

### 安装依赖
```bash
pip install python-telegram-bot requests
```

### 运行Bot
```bash
python tg_monitor_dingtalk.py
```

### 测试流程
1. 在要监控的TG群组发送包含关键词的消息，例如：
   ```
   今天有个大优惠，限时特价！
   ```
2. 观察控制台输出
3. 检查钉钉群是否收到通知

---

## 第五步：后台部署（Linux服务器）

### 使用 nohup
```bash
nohup python tg_monitor_dingtalk.py > bot.log 2>&1 &
```

### 使用 screen
```bash
screen -S tg_bot
python tg_monitor_dingtalk.py
# Ctrl+A, D 分离会话
# screen -r tg_bot 重新连接
```

### 使用 systemd（推荐）

创建服务文件:
```bash
sudo nano /etc/systemd/system/tg-dingtalk-bot.service
```

写入内容:
```ini
[Unit]
Description=TG DingTalk Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/your/bot
ExecStart=/usr/bin/python3 /path/to/your/bot/tg_monitor_dingtalk.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务:
```bash
sudo systemctl daemon-reload
sudo systemctl enable tg-dingtalk-bot
sudo systemctl start tg-dingtalk-bot
sudo systemctl status tg-dingtalk-bot
```

查看日志:
```bash
sudo journalctl -u tg-dingtalk-bot -f
```

---

## 常见问题

### Q: 钉钉收不到消息？
**检查清单**:
1. Webhook地址和密钥是否正确
2. Bot是否在源群组中
3. 源群组的隐私模式是否关闭 (找 @BotFather 设置)
4. 查看控制台是否有错误日志

### Q: 如何@特定人而不是@所有人？
修改代码中的 `at` 部分:
```python
"at": {
    "atMobiles": ["13800138000"],  # 要@的手机号
    "isAtAll": False
}
```

### Q: 消息太长被截断？
修改代码中的长度限制:
```python
if len(content) > 500:  # 改为更大的值
    content = content[:500] + "..."
```

钉钉限制：
- 文本消息：最长4096字符
- Markdown消息：最长4096字符

### Q: 如何添加更多钉钉群？
复制 `send_dingtalk_markdown` 调用，使用不同的 Webhook:
```python
# 发送到群1
send_dingtalk_markdown(..., webhook=WEBHOOK_1)
# 发送到群2
send_dingtalk_markdown(..., webhook=WEBHOOK_2)
```

---

## 安全提醒

1. **不要泄露 Bot Token** - 任何人拿到都可以控制你的Bot
2. **不要泄露钉钉密钥** - 可能被人恶意发送消息
3. **使用环境变量** - 生产环境建议将敏感信息放入环境变量

示例:
```python
import os
BOT_TOKEN = os.environ.get("TG_BOT_TOKEN")
DINGTALK_WEBHOOK = os.environ.get("DINGTALK_WEBHOOK")
DINGTALK_SECRET = os.environ.get("DINGTALK_SECRET")
```

运行前设置环境变量:
```bash
export TG_BOT_TOKEN="your_token"
export DINGTALK_WEBHOOK="your_webhook"
export DINGTALK_SECRET="your_secret"
python tg_monitor_dingtalk.py
```
