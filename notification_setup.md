# 多通道通知配置指南

## 快速开始（推荐方案）

### 方案1: Telegram私聊通知（最简单）

**步骤**:
1. 在TG中搜索 `@userinfobot`
2. 发送任意消息，它会回复你的User ID
3. 修改代码中的 `YOUR_USER_ID`
4. 给Bot发送 `/start` 命令（否则Bot不能私聊你）

```python
YOUR_USER_ID = 123456789  # 替换为你的ID
```

**优点**: 免费、即时、支持富文本

---

### 方案2: 邮件通知

**Gmail配置示例**:
```python
EMAIL_ENABLED = True
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "your_email@gmail.com"
SMTP_PASSWORD = "xxxx xxxx xxxx xxxx"  # 应用专用密码
EMAIL_TO = "your_email@gmail.com"  # 或手机号邮箱
```

**获取Gmail应用密码**:
1. 访问 https://myaccount.google.com/apppasswords
2. 生成16位应用密码
3. 填入代码中

**手机号邮箱**（短信提醒）:
- 中国移动: `138xxxx@139.com`
- 中国联通: `138xxxx@wo.cn`
- 中国电信: `138xxxx@189.cn`

---

### 方案3: 钉钉机器人

**步骤**:
1. 在钉钉群 → 群设置 → 智能群助手 → 添加机器人
2. 选择"自定义"机器人
3. 复制Webhook地址和加签密钥
4. 修改配置：

```python
DINGTALK_ENABLED = True
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=xxx"
DINGTALK_SECRET = "SECxxx"  # 加签密钥
```

---

### 方案4: 飞书机器人

**步骤**:
1. 在飞书群 → 设置 → 群机器人 → 添加机器人
2. 选择"自定义机器人"
3. 复制Webhook地址
4. 修改配置：

```python
FEISHU_ENABLED = True
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
```

---

### 方案5: Pushover（专业推送）

**适合**: iOS/Android用户，需要可靠推送

**步骤**:
1. 下载 Pushover App（一次性费用 $5）
2. 注册账号 https://pushover.net
3. 创建应用获取 `APP_TOKEN`
4. 获取用户 `USER_KEY`
5. 修改配置：

```python
PUSHOVER_ENABLED = True
PUSHOVER_APP_TOKEN = "azGDORePK8gMaC0QOYAMyEEuzJnyUi"
PUSHOVER_USER_KEY = "uQiRzpo4DXghDmr9QzzfQu27cmVRsG"
```

---

## 推荐组合

| 场景 | 推荐方案 |
|------|----------|
| 已有TG | TG私聊 |
| 国内用户 | 钉钉/飞书 |
| 追求稳定 | Pushover |
| 免费+可靠 | 邮件 |

---

## 测试

运行后，在源群组发送包含关键词的消息，检查是否收到通知：

```bash
python tg_monitor_with_notifications.py
```

查看日志输出确认发送状态。
