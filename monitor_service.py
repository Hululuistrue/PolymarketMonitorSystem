"""
监控服务 - 主监控循环
"""

import asyncio
import time
import schedule
import threading
from datetime import datetime
from typing import Dict, Any
import logging

from config import config
from data_fetcher import PolymarketDataFetcher
from database import DatabaseManager
from notification import NotificationManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolymarketMonitorService:
    """Polymarket监控服务"""
    
    def __init__(self):
        self.fetcher = PolymarketDataFetcher()
        self.db = DatabaseManager()
        self.notifier = NotificationManager()
        self.is_running = False
        self.last_update_time = None
        self.market_data = {}
        self.analysis = {}
        
    async def initialize(self):
        """初始化服务"""
        logger.info("正在初始化Polymarket监控服务...")
        
        # 初始化数据获取器
        await self.fetcher.init_session()
        
        # 连接数据库
        if not self.db.connect_postgres():
            logger.error("无法连接PostgreSQL数据库")
            return False
        
        if not self.db.connect_redis():
            logger.warning("无法连接Redis，缓存功能将不可用")
        
        # 初始化通知管理器
        if not self.notifier.initialize():
            logger.warning("通知管理器初始化失败，通知功能将不可用")
        
        logger.info("Polymarket监控服务初始化完成")
        return True
    
    async def update_market_data(self):
        """更新市场数据"""
        try:
            logger.info("开始更新市场数据...")
            
            # 获取市场数据
            market_data = await self.fetcher.fetch_all_markets()
            
            if not market_data:
                logger.warning("未获取到市场数据，尝试使用缓存数据")
                cached_data = self.db.get_cached_markets()
                if cached_data:
                    market_data = cached_data
                else:
                    logger.error("无法获取市场数据，跳过本次更新")
                    return False
            
            # 分析市场趋势
            analysis = self.fetcher.analyze_market_trends(market_data)
            
            # 保存到数据库
            self.db.save_market_data(market_data)
            self.db.save_alerts(analysis.get("alerts", []))
            
            # 缓存数据
            self.db.cache_market_data(market_data, analysis)
            
            # 更新内存数据
            self.market_data = market_data
            self.analysis = analysis
            self.last_update_time = datetime.now()
            
            # 发送通知
            await self._send_notifications(analysis)
            
            logger.info(f"市场数据更新完成: {len(market_data)} 个市场，{len(analysis.get('alerts', []))} 个警报")
            return True
            
        except Exception as e:
            logger.error(f"更新市场数据失败: {e}")
            return False
    
    async def _send_notifications(self, analysis: Dict[str, Any]):
        """发送通知"""
        try:
            alerts = analysis.get("alerts", [])
            tech_count = analysis.get("tech_count", 0)
            politics_count = analysis.get("politics_count", 0)
            total_volume = analysis.get("total_volume", 0)
            
            # 高严重性警报通知
            high_alerts = [a for a in alerts if a.get("severity") == "high"]
            if high_alerts:
                for alert in high_alerts[:3]:  # 最多发送3个高严重性警报
                    await self.notifier.send_alert(alert)
            
            # 定期状态报告
            report_time = datetime.now()
            if report_time.minute % 30 == 0:  # 每30分钟发送一次状态报告
                status_message = (
                    f"📊 Polymarket监控状态报告\n"
                    f"更新时间: {report_time.strftime('%H:%M')}\n"
                    f"总市场数: {analysis.get('total_markets', 0)}\n"
                    f"科技类市场: {tech_count}\n"
                    f"政治类市场: {politics_count}\n"
                    f"总交易量: ${total_volume:,.0f}\n"
                    f"活跃警报: {len(alerts)} 个"
                )
                await self.notifier.send_status_report(status_message)
            
        except Exception as e:
            logger.error(f"发送通知失败: {e}")
    
    async def monitor_loop(self):
        """监控主循环"""
        logger.info("启动Polymarket监控循环...")
        self.is_running = True
        
        try:
            while self.is_running:
                start_time = time.time()
                
                # 更新市场数据
                success = await self.update_market_data()
                
                if success:
                    # 记录更新日志
                    update_duration = time.time() - start_time
                    logger.info(f"监控循环完成，耗时: {update_duration:.2f}秒")
                else:
                    logger.warning("监控循环更新失败")
                
                # 等待下一次更新
                await asyncio.sleep(config.UPDATE_INTERVAL)
                
        except asyncio.CancelledError:
            logger.info("监控循环被取消")
        except Exception as e:
            logger.error(f"监控循环异常: {e}")
        finally:
            self.is_running = False
            await self.shutdown()
    
    async def get_tech_markets(self, limit: int = 10) -> Dict[str, Any]:
        """获取科技类市场数据"""
        try:
            # 先从内存获取
            if self.market_data:
                tech_markets = [
                    market for market in self.market_data.values()
                    if market.get("is_tech")
                ]
                tech_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)
                return {"markets": tech_markets[:limit], "source": "memory"}
            
            # 从数据库获取
            db_markets = self.db.get_tech_markets(limit)
            return {"markets": db_markets, "source": "database"}
            
        except Exception as e:
            logger.error(f"获取科技类市场失败: {e}")
            return {"markets": [], "source": "error", "error": str(e)}
    
    async def get_politics_markets(self, limit: int = 10) -> Dict[str, Any]:
        """获取政治类市场数据"""
        try:
            # 先从内存获取
            if self.market_data:
                politics_markets = [
                    market for market in self.market_data.values()
                    if market.get("is_politics")
                ]
                politics_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)
                return {"markets": politics_markets[:limit], "source": "memory"}
            
            # 从数据库获取
            db_markets = self.db.get_politics_markets(limit)
            return {"markets": db_markets, "source": "database"}
            
        except Exception as e:
            logger.error(f"获取政治类市场失败: {e}")
            return {"markets": [], "source": "error", "error": str(e)}
    
    async def get_market_analysis(self) -> Dict[str, Any]:
        """获取市场分析"""
        try:
            if self.analysis:
                return {"analysis": self.analysis, "source": "memory"}
            
            cached_analysis = self.db.get_cached_analysis()
            if cached_analysis:
                return {"analysis": cached_analysis, "source": "cache"}
            
            return {"analysis": {}, "source": "empty"}
            
        except Exception as e:
            logger.error(f"获取市场分析失败: {e}")
            return {"analysis": {}, "source": "error", "error": str(e)}
    
    async def get_alerts(self, limit: int = 20, severity: Optional[str] = None) -> Dict[str, Any]:
        """获取警报"""
        try:
            alerts = self.db.get_recent_alerts(limit, severity)
            return {"alerts": alerts, "count": len(alerts)}
            
        except Exception as e:
            logger.error(f"获取警报失败: {e}")
            return {"alerts": [], "count": 0, "error": str(e)}
    
    async def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        try:
            status = {
                "is_running": self.is_running,
                "last_update_time": self.last_update_time.isoformat() if self.last_update_time else None,
                "market_count": len(self.market_data),
                "tech_count": len([m for m in self.market_data.values() if m.get("is_tech")]),
                "politics_count": len([m for m in self.market_data.values() if m.get("is_politics")]),
                "alert_count": len(self.analysis.get("alerts", [])),
                "database_connected": self.db.pg_conn is not None,
                "redis_connected": self.db.redis_client is not None,
                "notification_enabled": self.notifier.is_enabled(),
                "update_interval": config.UPDATE_INTERVAL,
                "timestamp": datetime.now().isoformat(),
            }
            return status
            
        except Exception as e:
            logger.error(f"获取系统状态失败: {e}")
            return {"error": str(e)}
    
    async def shutdown(self):
        """关闭服务"""
        logger.info("正在关闭Polymarket监控服务...")
        
        self.is_running = False
        
        # 关闭数据获取器
        await self.fetcher.close_session()
        
        # 关闭数据库连接
        self.db.close()
        
        # 关闭通知管理器
        await self.notifier.shutdown()
        
        logger.info("Polymarket监控服务已关闭")


# 全局监控服务实例
_monitor_service = None

def get_monitor_service() -> PolymarketMonitorService:
    """获取监控服务实例"""
    global _monitor_service
    if _monitor_service is None:
        _monitor_service = PolymarketMonitorService()
    return _monitor_service

async def start_monitor_service():
    """启动监控服务"""
    service = get_monitor_service()
    
    # 初始化服务
    if not await service.initialize():
        logger.error("监控服务初始化失败")
        return False
    
    # 启动监控循环
    asyncio.create_task(service.monitor_loop())
    
    logger.info("Polymarket监控服务已启动")
    return True

async def stop_monitor_service():
    """停止监控服务"""
    service = get_monitor_service()
    await service.shutdown()
    logger.info("Polymarket监控服务已停止")