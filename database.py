"""
数据库模块 - 存储市场数据
"""

import psycopg2
import redis
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.pg_conn = None
        self.redis_client = None
        
    def connect_postgres(self):
        """连接PostgreSQL数据库"""
        try:
            self.pg_conn = psycopg2.connect(**config.DATABASE_CONFIG)
            logger.info("PostgreSQL连接成功")
            self._init_postgres_tables()
            return True
        except Exception as e:
            logger.error(f"PostgreSQL连接失败: {e}")
            return False
    
    def connect_redis(self):
        """连接Redis"""
        try:
            self.redis_client = redis.Redis(**config.REDIS_CONFIG)
            # 测试连接
            self.redis_client.ping()
            logger.info("Redis连接成功")
            return True
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            return False
    
    def _init_postgres_tables(self):
        """初始化PostgreSQL表"""
        try:
            cursor = self.pg_conn.cursor()
            
            # 市场表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS markets (
                id VARCHAR(100) PRIMARY KEY,
                question TEXT NOT NULL,
                volume DECIMAL(20, 2),
                liquidity DECIMAL(20, 2),
                category VARCHAR(100),
                tags TEXT[],
                is_tech BOOLEAN DEFAULT FALSE,
                is_politics BOOLEAN DEFAULT FALSE,
                popularity_score DECIMAL(5, 3),
                end_date TIMESTAMP,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            
            # 市场结果表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_outcomes (
                id VARCHAR(100) PRIMARY KEY,
                market_id VARCHAR(100) REFERENCES markets(id) ON DELETE CASCADE,
                name VARCHAR(200) NOT NULL,
                price DECIMAL(10, 4),
                volume DECIMAL(20, 2),
                probability DECIMAL(5, 4),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            
            # 市场历史数据表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_history (
                id SERIAL PRIMARY KEY,
                market_id VARCHAR(100) REFERENCES markets(id) ON DELETE CASCADE,
                timestamp TIMESTAMP NOT NULL,
                volume DECIMAL(20, 2),
                liquidity DECIMAL(20, 2),
                avg_price DECIMAL(10, 4),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            
            # 警报表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id SERIAL PRIMARY KEY,
                market_id VARCHAR(100),
                alert_type VARCHAR(50) NOT NULL,
                severity VARCHAR(20) NOT NULL,
                message TEXT NOT NULL,
                data JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                acknowledged BOOLEAN DEFAULT FALSE
            )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_markets_category ON markets(category)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_markets_is_tech ON markets(is_tech)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_markets_is_politics ON markets(is_politics)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_markets_popularity ON markets(popularity_score DESC)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_history_market_id ON market_history(market_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_history_timestamp ON market_history(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at DESC)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity)")
            
            self.pg_conn.commit()
            cursor.close()
            logger.info("PostgreSQL表初始化完成")
            
        except Exception as e:
            logger.error(f"初始化PostgreSQL表失败: {e}")
            if self.pg_conn:
                self.pg_conn.rollback()
    
    def save_market_data(self, market_data: Dict[str, Dict]):
        """保存市场数据到数据库"""
        try:
            cursor = self.pg_conn.cursor()
            
            for market_id, market in market_data.items():
                # 插入或更新市场数据
                cursor.execute("""
                INSERT INTO markets (
                    id, question, volume, liquidity, category, tags,
                    is_tech, is_politics, popularity_score, end_date,
                    created_at, updated_at, last_updated
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    question = EXCLUDED.question,
                    volume = EXCLUDED.volume,
                    liquidity = EXCLUDED.liquidity,
                    category = EXCLUDED.category,
                    tags = EXCLUDED.tags,
                    is_tech = EXCLUDED.is_tech,
                    is_politics = EXCLUDED.is_politics,
                    popularity_score = EXCLUDED.popularity_score,
                    end_date = EXCLUDED.end_date,
                    updated_at = EXCLUDED.updated_at,
                    last_updated = EXCLUDED.last_updated
                """, (
                    market_id,
                    market.get("question"),
                    market.get("volume"),
                    market.get("liquidity"),
                    market.get("category"),
                    market.get("tags", []),
                    market.get("is_tech", False),
                    market.get("is_politics", False),
                    market.get("popularity_score", 0),
                    market.get("end_date"),
                    market.get("created_at"),
                    market.get("updated_at"),
                    datetime.now(),
                ))
                
                # 删除旧的结果数据
                cursor.execute("DELETE FROM market_outcomes WHERE market_id = %s", (market_id,))
                
                # 插入新的结果数据
                for outcome in market.get("outcomes", []):
                    cursor.execute("""
                    INSERT INTO market_outcomes (
                        id, market_id, name, price, volume, probability
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        outcome.get("id"),
                        market_id,
                        outcome.get("name"),
                        outcome.get("price"),
                        outcome.get("volume"),
                        outcome.get("probability"),
                    ))
                
                # 保存历史数据快照
                cursor.execute("""
                INSERT INTO market_history (
                    market_id, timestamp, volume, liquidity, avg_price
                ) VALUES (%s, %s, %s, %s, %s)
                """, (
                    market_id,
                    datetime.now(),
                    market.get("volume"),
                    market.get("liquidity"),
                    self._calculate_avg_price(market.get("outcomes", [])),
                ))
            
            self.pg_conn.commit()
            cursor.close()
            logger.info(f"保存了 {len(market_data)} 个市场数据到数据库")
            
        except Exception as e:
            logger.error(f"保存市场数据失败: {e}")
            if self.pg_conn:
                self.pg_conn.rollback()
    
    def _calculate_avg_price(self, outcomes: List[Dict]) -> float:
        """计算平均价格"""
        if not outcomes:
            return 0.0
        
        total_price = sum(outcome.get("price", 0) for outcome in outcomes)
        return total_price / len(outcomes)
    
    def save_alerts(self, alerts: List[Dict]):
        """保存警报到数据库"""
        try:
            cursor = self.pg_conn.cursor()
            
            for alert in alerts:
                cursor.execute("""
                INSERT INTO alerts (
                    market_id, alert_type, severity, message, data
                ) VALUES (%s, %s, %s, %s, %s)
                """, (
                    alert.get("market_id"),
                    alert.get("type"),
                    alert.get("severity"),
                    alert.get("message"),
                    json.dumps(alert),
                ))
            
            self.pg_conn.commit()
            cursor.close()
            
            if alerts:
                logger.info(f"保存了 {len(alerts)} 个警报到数据库")
                
        except Exception as e:
            logger.error(f"保存警报失败: {e}")
            if self.pg_conn:
                self.pg_conn.rollback()
    
    def cache_market_data(self, market_data: Dict[str, Dict], analysis: Dict[str, Any]):
        """缓存数据到Redis"""
        try:
            if not self.redis_client:
                return
            
            # 缓存市场数据
            cache_key = "polymarket:markets:latest"
            self.redis_client.setex(
                cache_key,
                300,  # 5分钟过期
                json.dumps(market_data)
            )
            
            # 缓存分析结果
            analysis_key = "polymarket:analysis:latest"
            self.redis_client.setex(
                analysis_key,
                300,  # 5分钟过期
                json.dumps(analysis)
            )
            
            # 缓存科技类市场
            tech_markets = [m for m in market_data.values() if m.get("is_tech")]
            tech_key = "polymarket:markets:tech"
            self.redis_client.setex(
                tech_key,
                300,
                json.dumps(tech_markets[:20])  # 只缓存前20个
            )
            
            # 缓存政治类市场
            politics_markets = [m for m in market_data.values() if m.get("is_politics")]
            politics_key = "polymarket:markets:politics"
            self.redis_client.setex(
                politics_key,
                300,
                json.dumps(politics_markets[:20])  # 只缓存前20个
            )
            
            logger.info("数据已缓存到Redis")
            
        except Exception as e:
            logger.error(f"缓存数据失败: {e}")
    
    def get_cached_markets(self) -> Optional[Dict]:
        """从Redis获取缓存的市场数据"""
        try:
            if not self.redis_client:
                return None
            
            cache_key = "polymarket:markets:latest"
            cached_data = self.redis_client.get(cache_key)
            
            if cached_data:
                return json.loads(cached_data)
            return None
            
        except Exception as e:
            logger.error(f"获取缓存数据失败: {e}")
            return None
    
    def get_cached_analysis(self) -> Optional[Dict]:
        """从Redis获取缓存的分析结果"""
        try:
            if not self.redis_client:
                return None
            
            analysis_key = "polymarket:analysis:latest"
            cached_analysis = self.redis_client.get(analysis_key)
            
            if cached_analysis:
                return json.loads(cached_analysis)
            return None
            
        except Exception as e:
            logger.error(f"获取缓存分析失败: {e}")
            return None
    
    def get_tech_markets(self, limit: int = 10) -> List[Dict]:
        """获取科技类市场"""
        try:
            cursor = self.pg_conn.cursor()
            
            cursor.execute("""
            SELECT m.*, 
                   ARRAY_AGG(
                       json_build_object(
                           'id', mo.id,
                           'name', mo.name,
                           'price', mo.price,
                           'probability', mo.probability
                       )
                   ) as outcomes
            FROM markets m
            LEFT JOIN market_outcomes mo ON m.id = mo.market_id
            WHERE m.is_tech = TRUE
            GROUP BY m.id
            ORDER BY m.volume DESC
            LIMIT %s
            """, (limit,))
            
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            
            markets = []
            for row in rows:
                market = dict(zip(columns, row))
                markets.append(market)
            
            cursor.close()
            return markets
            
        except Exception as e:
            logger.error(f"获取科技类市场失败: {e}")
            return []
    
    def get_politics_markets(self, limit: int = 10) -> List[Dict]:
        """获取政治类市场"""
        try:
            cursor = self.pg_conn.cursor()
            
            cursor.execute("""
            SELECT m.*, 
                   ARRAY_AGG(
                       json_build_object(
                           'id', mo.id,
                           'name', mo.name,
                           'price', mo.price,
                           'probability', mo.probability
                       )
                   ) as outcomes
            FROM markets m
            LEFT JOIN market_outcomes mo ON m.id = mo.market_id
            WHERE m.is_politics = TRUE
            GROUP BY m.id
            ORDER BY m.volume DESC
            LIMIT %s
            """, (limit,))
            
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            
            markets = []
            for row in rows:
                market = dict(zip(columns, row))
                markets.append(market)
            
            cursor.close()
            return markets
            
        except Exception as e:
            logger.error(f"获取政治类市场失败: {e}")
            return []
    
    def get_recent_alerts(self, limit: int = 20, severity: Optional[str] = None) -> List[Dict]:
        """获取最近的警报"""
        try:
            cursor = self.pg_conn.cursor()
            
            if severity:
                cursor.execute("""
                SELECT * FROM alerts
                WHERE severity = %s
                ORDER BY created_at DESC
                LIMIT %s
                """, (severity, limit))
            else:
                cursor.execute("""
                SELECT * FROM alerts
                ORDER BY created_at DESC
                LIMIT %s
                """, (limit,))
            
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            
            alerts = []
            for row in rows:
                alert = dict(zip(columns, row))
                alerts.append(alert)
            
            cursor.close()
            return alerts
            
        except Exception as e:
            logger.error(f"获取警报失败: {e}")
            return []
    
    def get_market_history(self, market_id: str, hours: int = 24) -> List[Dict]:
        """获取市场历史数据"""
        try:
            cursor = self.pg_conn.cursor()
            
            start_time = datetime.now() - timedelta(hours=hours)
            
            cursor.execute("""
            SELECT * FROM market_history
            WHERE market_id = %s AND timestamp >= %s
            ORDER BY timestamp ASC
            """, (market_id, start_time))
            
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            
            history = []
            for row in rows:
                record = dict(zip(columns, row))
                history.append(record)
            
            cursor.close()
            return history
            
        except Exception as e:
            logger.error(f"获取市场历史失败: {e}")
            return []
    
    def close(self):
        """关闭数据库连接"""
        try:
            if self.pg_conn:
                self.pg_conn.close()
                logger.info("PostgreSQL连接已关闭")
            
            if self.redis_client:
                self.redis_client.close()
                logger.info("Redis连接已关闭")
                
        except Exception as e:
            logger.error(f"关闭数据库连接失败: {e}")