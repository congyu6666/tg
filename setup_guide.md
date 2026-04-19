# TG消息监控Bot - 设置指南

## 1. 创建Bot

1. 在Telegram中搜索 `@BotFather`
2. 发送 `/newbot` 命令
3. 按提示设置Bot名称和用户名
4. 获得 **Bot Token** (格式: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

## 2. 获取群组ID

### 方法1：通过Bot获取
1. 将Bot添加到目标群组
2. 在群组中发送任意消息
3. 访问: `https://api.telegram.org/bot<你的Token>/getUpdates`
4. 查找 `"chat":{"id":-100xxxxxxxxx` 字段

### 方法2：使用 @userinfobot
1. 在群组中转发一条消息给 @userinfobot
2. 它会返回群组ID

**注意**: 群组ID通常以 `-100` 开头

## 3. 配置Bot

编辑 `tg_monitor_bot.py` 文件，修改以下配置：

```python
BOT_TOKEN = "你的Bot Token"
SOURCE_GROUP_ID = -100源群组ID
TARGET_GROUP_ID = -100目标群组ID
```

## 4. 自定义过滤规则

### 关键词过滤
```python
KEYWORDS = [
    "优惠",
    "特价",
    "你想监控的任何词",
]
```

### 正则表达式过滤
```python
REGEX_PATTERNS = [
    r"\d+%\s* off",    # 匹配折扣信息
    r"price.*\d+",     # 匹配价格信息
]
```

## 5. 运行Bot

```bash
# 安装依赖
pip install -r requirements.txt

# 运行Bot
python tg_monitor_bot.py
```

## 6. 后台运行（Linux/Mac）

```bash
# 使用nohup
nohup python tg_monitor_bot.py > bot.log 2>&1 &

# 或使用screen
screen -S tg_bot
python tg_monitor_bot.py
# Ctrl+A, D 分离会话
```

## 7. 注意事项

1. **隐私模式**: 新创建的Bot默认启用隐私模式，只能看到：
   - @提到Bot的消息
   - 回复Bot的消息
   - 命令消息

   **解决方法**: 
   - 在群组中发送 `/setprivacy` 给 @BotFather
   - 选择你的Bot，设置为 **Disabled**
   - 将Bot重新加入群组

2. **权限**: 确保Bot在目标群组有发送消息权限

3. **稳定性**: 建议使用VPS或云服务器24小时运行
