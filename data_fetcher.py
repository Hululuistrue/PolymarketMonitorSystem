"""
Polymarket数据获取模块
"""

import asyncio
import aiohttp
import requests
import json
import time
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime, timedelta

from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolymarketDataFetcher:
    """Polymarket数据获取器"""
    
    def __init__(self):
        self.session = None
        self.last_update = {}
        self.market_cache = {}
        
    async def init_session(self):
        """初始化aiohttp会话"""
        if not self.session:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """关闭会话"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def fetch_all_markets(self) -> Dict[str, Any]:
        """获取所有市场数据"""
        try:
            # 使用Polymarket的GraphQL API
            query = """
            query {
                markets(first: 100, orderBy: volume, orderDirection: desc) {
                    id
                    question
                    volume
                    liquidity
                    endDate
                    outcomes {
                        id
                        name
                        price
                        volume
                    }
                    category
                    tags
                    createdAt
                    updatedAt
                }
            }
            """
            
            headers = {
                "Content-Type": "application/json",
            }
            
            async with self.session.post(
                config.POLYMARKET_GRAPHQL_ENDPOINT,
                json={"query": query},
                headers=headers
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    markets = data.get("data", {}).get("markets", [])
                    
                    # 处理市场数据
                    processed_markets = {}
                    for market in markets:
                        market_id = market.get("id")
                        if market_id:
                            processed_markets[market_id] = self._process_market_data(market)
                    
                    logger.info(f"成功获取 {len(processed_markets)} 个市场数据")
                    return processed_markets
                else:
                    logger.error(f"API请求失败: {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"获取市场数据失败: {e}")
            return {}
    
    def _process_market_data(self, market: Dict) -> Dict:
        """处理单个市场数据"""
        try:
            # 提取基本信息
            market_id = market.get("id", "")
            question = market.get("question", "")
            volume = float(market.get("volume", 0))
            liquidity = float(market.get("liquidity", 0))
            category = market.get("category", "uncategorized")
            tags = market.get("tags", [])
            
            # 处理结果选项
            outcomes = []
            total_probability = 0
            for outcome in market.get("outcomes", []):
                outcome_id = outcome.get("id", "")
                outcome_name = outcome.get("name", "")
                outcome_price = float(outcome.get("price", 0))
                outcome_volume = float(outcome.get("volume", 0))
                
                # 价格转换为概率（1/价格）
                probability = 1 / outcome_price if outcome_price > 0 else 0
                total_probability += probability
                
                outcomes.append({
                    "id": outcome_id,
                    "name": outcome_name,
                    "price": outcome_price,
                    "volume": outcome_volume,
                    "probability": probability,
                })
            
            # 归一化概率
            if total_probability > 0:
                for outcome in outcomes:
                    outcome["probability"] = outcome["probability"] / total_probability
            
            # 计算市场热度
            popularity_score = self._calculate_popularity_score(volume, liquidity, len(outcomes))
            
            # 分类标签
            is_tech = self._is_tech_market(question, tags)
            is_politics = self._is_politics_market(question, tags)
            
            processed_data = {
                "id": market_id,
                "question": question,
                "volume": volume,
                "liquidity": liquidity,
                "category": category,
                "tags": tags,
                "outcomes": outcomes,
                "popularity_score": popularity_score,
                "is_tech": is_tech,
                "is_politics": is_politics,
                "last_updated": datetime.now().isoformat(),
                "end_date": market.get("endDate"),
                "created_at": market.get("createdAt"),
                "updated_at": market.get("updatedAt"),
            }
            
            return processed_data
            
        except Exception as e:
            logger.error(f"处理市场数据失败: {e}")
            return {}
    
    def _calculate_popularity_score(self, volume: float, liquidity: float, num_outcomes: int) -> float:
        """计算市场热度分数"""
        try:
            # 基础分数：交易量权重
            volume_score = min(volume / 1000000, 1.0)  # 每100万美元得1分，最高1分
            
            # 流动性分数
            liquidity_score = min(liquidity / 500000, 1.0)  # 每50万美元得1分，最高1分
            
            # 选项数量分数（选项越多越复杂）
            options_score = min(num_outcomes / 10, 1.0)  # 每10个选项得1分，最高1分
            
            # 综合分数
            popularity = (volume_score * 0.5 + liquidity_score * 0.3 + options_score * 0.2)
            
            return round(popularity, 3)
            
        except:
            return 0.0
    
    def _is_tech_market(self, question: str, tags: List[str]) -> bool:
        """判断是否为科技类市场"""
        question_lower = question.lower()
        tags_lower = [tag.lower() for tag in tags]
        
        # 检查关键词
        for keyword in config.TECH_KEYWORDS:
            if keyword.lower() in question_lower:
                return True
        
        # 检查标签
        for tag in tags_lower:
            if any(keyword.lower() in tag for keyword in config.TECH_KEYWORDS):
                return True
        
        return False
    
    def _is_politics_market(self, question: str, tags: List[str]) -> bool:
        """判断是否为政治类市场"""
        question_lower = question.lower()
        tags_lower = [tag.lower() for tag in tags]
        
        # 检查关键词
        for keyword in config.POLITICS_KEYWORDS:
            if keyword.lower() in question_lower:
                return True
        
        # 检查标签
        for tag in tags_lower:
            if any(keyword.lower() in tag for keyword in config.POLITICS_KEYWORDS):
                return True
        
        return False
    
    async def fetch_market_details(self, market_id: str) -> Dict:
        """获取特定市场的详细数据"""
        try:
            query = """
            query GetMarket($id: ID!) {
                market(id: $id) {
                    id
                    question
                    volume
                    liquidity
                    endDate
                    outcomes {
                        id
                        name
                        price
                        volume
                    }
                    category
                    tags
                    createdAt
                    updatedAt
                    resolution
                    resolved
                    resolutionDate
                }
            }
            """
            
            variables = {"id": market_id}
            
            async with self.session.post(
                config.POLYMARKET_GRAPHQL_ENDPOINT,
                json={"query": query, "variables": variables},
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    market = data.get("data", {}).get("market", {})
                    return self._process_market_data(market)
                else:
                    logger.error(f"获取市场详情失败: {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"获取市场详情失败: {e}")
            return {}
    
    async def fetch_historical_prices(self, market_id: str, hours: int = 24) -> List[Dict]:
        """获取历史价格数据"""
        try:
            # 这里需要Polymarket的历史价格API
            # 暂时返回模拟数据
            return self._generate_mock_historical_data(market_id, hours)
            
        except Exception as e:
            logger.error(f"获取历史价格失败: {e}")
            return []
    
    def _generate_mock_historical_data(self, market_id: str, hours: int) -> List[Dict]:
        """生成模拟历史数据（实际使用时需要真实API）"""
        historical_data = []
        now = datetime.now()
        
        for i in range(hours):
            timestamp = now - timedelta(hours=i)
            # 模拟价格波动
            base_price = 0.5 + (i % 10) * 0.05
            volume = 10000 + (i % 5) * 5000
            
            historical_data.append({
                "timestamp": timestamp.isoformat(),
                "price": round(base_price, 3),
                "volume": volume,
                "market_id": market_id,
            })
        
        return historical_data
    
    def analyze_market_trends(self, markets: Dict[str, Dict]) -> Dict[str, Any]:
        """分析市场趋势"""
        try:
            analysis = {
                "total_markets": len(markets),
                "total_volume": 0,
                "tech_markets": [],
                "politics_markets": [],
                "top_markets": [],
                "trending_categories": {},
                "alerts": [],
            }
            
            # 分类统计
            category_stats = {}
            tech_count = 0
            politics_count = 0
            
            for market_id, market in markets.items():
                # 总交易量
                analysis["total_volume"] += market.get("volume", 0)
                
                # 科技类市场
                if market.get("is_tech"):
                    tech_count += 1
                    analysis["tech_markets"].append({
                        "id": market_id,
                        "question": market.get("question"),
                        "volume": market.get("volume"),
                        "popularity": market.get("popularity_score"),
                    })
                
                # 政治类市场
                if market.get("is_politics"):
                    politics_count += 1
                    analysis["politics_markets"].append({
                        "id": market_id,
                        "question": market.get("question"),
                        "volume": market.get("volume"),
                        "popularity": market.get("popularity_score"),
                    })
                
                # 分类统计
                category = market.get("category", "uncategorized")
                if category not in category_stats:
                    category_stats[category] = {
                        "count": 0,
                        "total_volume": 0,
                        "markets": [],
                    }
                
                category_stats[category]["count"] += 1
                category_stats[category]["total_volume"] += market.get("volume", 0)
                category_stats[category]["markets"].append(market_id)
            
            # 热门市场（按交易量排序）
            sorted_markets = sorted(
                markets.items(),
                key=lambda x: x[1].get("volume", 0),
                reverse=True
            )[:10]
            
            analysis["top_markets"] = [
                {
                    "id": market_id,
                    "question": market.get("question"),
                    "volume": market.get("volume"),
                    "category": market.get("category"),
                    "popularity": market.get("popularity_score"),
                }
                for market_id, market in sorted_markets
            ]
            
            # 热门分类
            for category, stats in category_stats.items():
                if stats["count"] > 0:
                    analysis["trending_categories"][category] = {
                        "market_count": stats["count"],
                        "total_volume": stats["total_volume"],
                        "avg_volume": stats["total_volume"] / stats["count"] if stats["count"] > 0 else 0,
                    }
            
            # 生成警报
            analysis["alerts"] = self._generate_alerts(markets)
            
            # 添加统计信息
            analysis["tech_count"] = tech_count
            analysis["politics_count"] = politics_count
            analysis["category_stats"] = category_stats
            
            return analysis
            
        except Exception as e:
            logger.error(f"分析市场趋势失败: {e}")
            return {}
    
    def _generate_alerts(self, markets: Dict[str, Dict]) -> List[Dict]:
        """生成警报"""
        alerts = []
        
        for market_id, market in markets.items():
            # 检查价格异常波动
            # 这里需要历史数据对比，暂时简化
            volume = market.get("volume", 0)
            liquidity = market.get("liquidity", 0)
            
            # 交易量激增警报
            if volume > 1000000:  # 交易量超过100万美元
                alerts.append({
                    "type": "volume_surge",
                    "market_id": market_id,
                    "question": market.get("question"),
                    "volume": volume,
                    "severity": "high",
                    "message": f"市场交易量激增: ${volume:,.0f}",
                    "timestamp": datetime.now().isoformat(),
                })
            
            # 流动性不足警报
            if liquidity < 10000 and volume > 100000:  # 流动性低但交易量高
                alerts.append({
                    "type": "low_liquidity",
                    "market_id": market_id,
                    "question": market.get("question"),
                    "liquidity": liquidity,
                    "volume": volume,
                    "severity": "medium",
                    "message": f"市场流动性不足: ${liquidity:,.0f} (交易量: ${volume:,.0f})",
                    "timestamp": datetime.now().isoformat(),
                })
        
        return alerts