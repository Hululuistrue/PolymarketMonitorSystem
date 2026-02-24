"""
Polymarket监控系统配置
"""

import os
from typing import Dict, List

# 监控配置
class MonitorConfig:
    # 监控频率（秒）
    UPDATE_INTERVAL = 60  # 每分钟更新一次
    
    # 重点关注的市场类别
    FOCUS_CATEGORIES = [
        "technology",      # 科技
        "politics",        # 政治
        "finance",         # 金融
        "sports",          # 体育
        "entertainment",   # 娱乐
        "crypto",          # 加密货币
    ]
    
    # 科技类关键词
    TECH_KEYWORDS = [
        "AI", "artificial intelligence", "machine learning",
        "GPT", "OpenAI", "Anthropic", "Google", "Microsoft",
        "quantum", "blockchain", "crypto", "bitcoin", "ethereum",
        "NVIDIA", "Tesla", "Apple", "Meta", "Amazon",
        "AGI", "singularity", "robotics", "autonomous",
    ]
    
    # 政治类关键词
    POLITICS_KEYWORDS = [
        "election", "president", "congress", "senate",
        "Fed", "Federal Reserve", "interest rate",
        "war", "conflict", "sanctions", "diplomacy",
        "regulation", "policy", "law", "bill",
        "China", "Russia", "Iran", "Ukraine", "Taiwan",
        "trade", "tariff", "sanction",
    ]
    
    # 警报阈值
    ALERT_THRESHOLDS = {
        "price_change_1h": 0.10,      # 1小时内价格变化10%
        "volume_surge": 5.0,          # 交易量激增5倍
        "probability_shift": 0.20,    # 概率变化20%
        "liquidity_drop": 0.50,       # 流动性下降50%
    }
    
    # API配置
    POLYMARKET_API_BASE = "https://gamma-api.polymarket.com"
    POLYMARKET_GRAPHQL_ENDPOINT = "https://api.thegraph.com/subgraphs/name/polymarket/matic-markets-2"
    
    # 数据库配置
    DATABASE_CONFIG = {
        "host": "localhost",
        "port": 5432,
        "database": "polymarket_monitor",
        "user": "postgres",
        "password": os.getenv("DB_PASSWORD", "password123"),
    }
    
    # Redis配置
    REDIS_CONFIG = {
        "host": "localhost",
        "port": 6379,
        "db": 0,
        "password": os.getenv("REDIS_PASSWORD", None),
    }
    
    # 通知配置
    NOTIFICATION_CONFIG = {
        "telegram_bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "telegram_chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
        "enable_email": False,
        "email_smtp_server": os.getenv("EMAIL_SMTP_SERVER", ""),
        "email_from": os.getenv("EMAIL_FROM", ""),
        "email_to": os.getenv("EMAIL_TO", ""),
    }
    
    # Web界面配置
    WEB_CONFIG = {
        "host": "0.0.0.0",
        "port": 8080,
        "debug": True,
        "title": "Polymarket实时监控系统",
        "theme": "darkly",  # Bootstrap主题
    }

# 市场数据结构
class MarketData:
    def __init__(self):
        self.markets: Dict[str, Dict] = {}
        self.categories: Dict[str, List[str]] = {}
        self.trends: Dict[str, List[float]] = {}
        self.alerts: List[Dict] = []

config = MonitorConfig()