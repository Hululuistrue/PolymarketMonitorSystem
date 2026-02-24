# Polymarket Monitor System

Polymarket预测市场实时监控系统 - 支持科技/政治市场监控、Telegram警报和Web界面

## 🚀 系统特性

### 核心功能
- **实时市场监控**: 监控Polymarket预测市场的实时数据
- **多类别关注**: 重点关注科技、政治、金融、体育、娱乐、加密货币等类别
- **智能警报系统**: 基于交易量激增、价格异常、概率极端等条件触发警报
- **Telegram通知**: 实时发送警报到Telegram频道
- **Web界面**: 提供实时监控仪表板和警报面板
- **模拟数据支持**: 当API不可用时自动使用模拟数据

### 技术架构
- **后端**: FastAPI + asyncio (Python 3.9+)
- **数据库**: PostgreSQL (TimescaleDB扩展) + Redis缓存
- **前端**: HTML5 + JavaScript + Chart.js
- **通知**: Telegram Bot API
- **部署**: Docker Compose支持

## 📊 系统组件

### 1. 核心模块
- `config.py` - 系统配置和阈值设置
- `data_fetcher.py` - Polymarket数据获取器
- `database.py` - 数据库连接和操作
- `notification.py` - Telegram通知模块
- `monitor_service.py` - 监控服务主逻辑

### 2. 运行脚本
- `solution_a_main.py` - 方案A主程序（完整监控系统）
- `solution_a_simple.py` - 方案A简化版
- `quick_monitor.py` - 快速监控脚本
- `simple_monitor.py` - 简单监控脚本
- `start_monitor_fixed.py` - 修复版监控启动脚本
- `start_monitor_1hour.py` - 1小时监控脚本

### 3. Web接口
- `web_api.py` - FastAPI Web接口
- `web_interface.html` - Web监控界面（需要单独提供）

## 🛠️ 快速开始

### 环境要求
- Python 3.9+
- PostgreSQL 12+ (推荐TimescaleDB扩展)
- Redis 6+
- Telegram Bot Token

### 安装依赖
```bash
pip install -r requirements.txt
```

### 配置系统
1. 复制 `config.py.example` 为 `config.py`
2. 配置数据库连接、Redis连接、Telegram Bot Token
3. 设置监控阈值和关注的市场类别

### 运行监控系统
```bash
# 运行完整监控系统（方案A）
python solution_a_main.py

# 运行快速监控
python quick_monitor.py

# 运行Web接口
python web_api.py
```

## 🔧 配置说明

### 主要配置项
```python
# 监控频率（秒）
UPDATE_INTERVAL = 60

# 重点关注的市场类别
FOCUS_CATEGORIES = ["technology", "politics", "finance", "sports", "entertainment", "crypto"]

# 警报阈值
ALERT_THRESHOLDS = {
    "volume_surge": 5.0,      # 交易量激增倍数
    "price_change": 0.1,      # 价格变化阈值（10%）
    "probability_extreme": 0.2,  # 概率极端阈值（<20%或>80%）
    "liquidity_drop": 0.5,    # 流动性下降阈值（50%）
}

# Telegram配置
TELEGRAM_CONFIG = {
    "bot_token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID",
    "enabled": True,
}
```

### 数据库配置
```python
DATABASE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "polymarket_monitor",
    "user": "postgres",
    "password": "password",
}
```

## 📈 监控功能

### 市场数据获取
- 从Polymarket GraphQL API获取实时市场数据
- 市场分类和标签识别
- 交易量、价格、概率、流动性计算
- 历史数据存储和分析

### 警报检测
- **交易量激增**: 检测异常交易量增长
- **价格异常**: 检测价格大幅波动
- **概率极端**: 检测市场概率过于极端
- **流动性下降**: 检测市场流动性不足

### 通知系统
- Telegram实时警报
- 警报分级（信息、警告、严重）
- 警报历史记录
- 可配置的通知频率

## 🖥️ Web界面功能

### 监控仪表板
- 实时市场数据展示
- 市场分类统计
- 交易量趋势图
- 价格变化热图

### 警报面板
- 实时警报列表
- 警报详情查看
- 警报历史记录
- 警报过滤和搜索

### 系统状态
- 监控服务状态
- 数据库连接状态
- API可用性检查
- 系统资源监控

## 🚨 故障排除

### 常见问题
1. **API连接失败**: 检查网络连接和API密钥
2. **数据库连接失败**: 检查数据库配置和连接状态
3. **Telegram通知失败**: 检查Bot Token和Chat ID
4. **监控服务停止**: 检查日志文件和系统资源

### 调试方法
```bash
# 查看服务日志
tail -f monitor.log

# 测试数据获取
python -c "from data_fetcher import PolymarketDataFetcher; fetcher = PolymarketDataFetcher(); print(fetcher.get_market_data())"

# 测试Telegram通知
python -c "from notification import TelegramNotifier; notifier = TelegramNotifier(); notifier.send_alert('测试警报', 'info')"
```

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📞 联系方式

如有问题，请通过GitHub Issues提交。

---

**最后更新**: 2026-02-24
**版本**: 1.0.0
**状态**: ✅ 核心功能完整，支持实时监控和警报
