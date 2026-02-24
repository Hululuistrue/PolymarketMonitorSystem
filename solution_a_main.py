#!/usr/bin/env python3
"""
Polymarket 监控系统 - 方案A主程序
模拟系统 + Telegram警报 + Web界面
"""

import asyncio
import logging
from datetime import datetime, timedelta
import sys
import os
import signal

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import MonitorConfig
from data_fetcher import PolymarketDataFetcher
from database import DatabaseManager
from notification import TelegramNotifier
from web_api import WebAPI
from monitor_service import MonitorService

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('polymarket_monitor.log')
    ]
)
logger = logging.getLogger(__name__)

class SolutionA:
    """方案A：模拟系统 + Telegram警报 + Web界面"""
    
    def __init__(self):
        self.config = MonitorConfig()
        self.running = False
        
        # 初始化组件
        self.data_fetcher = PolymarketDataFetcher(self.config)
        self.db_manager = DatabaseManager(self.config)
        self.telegram_notifier = TelegramNotifier(self.config)
        self.web_api = WebAPI(self.config, self.db_manager)
        self.monitor_service = MonitorService(
            self.config, 
            self.data_fetcher, 
            self.db_manager, 
            self.telegram_notifier
        )
        
        logger.info("方案A系统初始化完成")
        
    async def initialize(self):
        """初始化系统"""
        try:
            # 初始化数据库
            await self.db_manager.initialize()
            logger.info("数据库初始化完成")
            
            # 初始化Telegram
            if self.config.telegram_bot_token and self.config.telegram_chat_id:
                await self.telegram_notifier.initialize()
                logger.info("Telegram通知器初始化完成")
            else:
                logger.warning("Telegram配置缺失，警报功能将受限")
                
            # 启动Web API
            web_task = asyncio.create_task(self.web_api.start())
            logger.info(f"Web API启动在 http://localhost:{self.config.web_port}")
            
            return True
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            return False
    
    async def run_monitoring_cycle(self):
        """运行监控周期"""
        try:
            logger.info("开始监控周期...")
            
            # 1. 获取市场数据
            markets = await self.data_fetcher.fetch_markets()
            if not markets:
                logger.warning("未获取到市场数据，使用模拟数据")
                markets = self.data_fetcher.generate_mock_markets()
            
            # 2. 处理市场数据
            processed_markets = []
            for market in markets:
                processed = self.data_fetcher.process_market(market)
                if processed:
                    processed_markets.append(processed)
            
            # 3. 保存到数据库
            if processed_markets:
                await self.db_manager.save_markets(processed_markets)
                logger.info(f"保存了 {len(processed_markets)} 个市场数据")
            
            # 4. 分析市场并生成警报
            alerts = await self.monitor_service.analyze_markets(processed_markets)
            
            # 5. 发送警报
            if alerts:
                await self.monitor_service.send_alerts(alerts)
                logger.info(f"发送了 {len(alerts)} 个警报")
            
            # 6. 生成监控报告
            report = await self.monitor_service.generate_report(processed_markets)
            if report:
                logger.info(f"监控报告: {report['summary']}")
                
                # 发送每日摘要
                now = datetime.utcnow()
                if now.hour == 8 and now.minute < 5:  # 每天UTC 08:00发送摘要
                    await self.telegram_notifier.send_daily_summary(report)
            
            return True
            
        except Exception as e:
            logger.error(f"监控周期执行失败: {e}")
            return False
    
    async def run_continuous_monitoring(self):
        """持续监控"""
        self.running = True
        
        # 设置信号处理
        def signal_handler(signum, frame):
            logger.info("收到停止信号，正在关闭...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info("开始持续监控...")
        
        while self.running:
            try:
                start_time = datetime.utcnow()
                
                # 运行监控周期
                success = await self.run_monitoring_cycle()
                
                if success:
                    # 计算下次运行时间
                    cycle_duration = (datetime.utcnow() - start_time).total_seconds()
                    sleep_time = max(60, 300 - cycle_duration)  # 至少60秒，最多5分钟间隔
                    
                    logger.info(f"监控周期完成，等待 {sleep_time:.0f} 秒后继续...")
                    await asyncio.sleep(sleep_time)
                else:
                    logger.warning("监控周期失败，等待60秒后重试...")
                    await asyncio.sleep(60)
                    
            except asyncio.CancelledError:
                logger.info("监控任务被取消")
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(60)
        
        logger.info("监控服务已停止")
    
    async def run_quick_test(self):
        """快速测试"""
        logger.info("运行快速测试...")
        
        # 生成模拟数据
        mock_markets = self.data_fetcher.generate_mock_markets()
        logger.info(f"生成了 {len(mock_markets)} 个模拟市场")
        
        # 处理市场
        processed_markets = []
        for market in mock_markets:
            processed = self.data_fetcher.process_market(market)
            if processed:
                processed_markets.append(processed)
        
        # 分析市场
        alerts = await self.monitor_service.analyze_markets(processed_markets)
        
        # 显示结果
        logger.info("=== 快速测试结果 ===")
        logger.info(f"总市场数: {len(processed_markets)}")
        logger.info(f"科技市场: {len([m for m in processed_markets if m['category'] == 'tech'])}")
        logger.info(f"政治市场: {len([m for m in processed_markets if m['category'] == 'politics'])}")
        logger.info(f"生成警报: {len(alerts)}")
        
        for i, alert in enumerate(alerts[:5], 1):  # 显示前5个警报
            logger.info(f"警报 {i}: {alert['type']} - {alert['market_title']}")
        
        # 发送测试警报
        if alerts and self.config.telegram_bot_token:
            test_alert = {
                'type': 'test',
                'market_title': '系统测试',
                'message': 'Polymarket监控系统测试成功！',
                'severity': 'info'
            }
            await self.telegram_notifier.send_alert(test_alert)
            logger.info("测试警报已发送到Telegram")
        
        return True

async def main():
    """主函数"""
    print("=== Polymarket 监控系统 - 方案A ===")
    print("模拟系统 + Telegram警报 + Web界面")
    print("=" * 50)
    
    solution = SolutionA()
    
    # 初始化
    print("正在初始化系统...")
    if not await solution.initialize():
        print("初始化失败，退出系统")
        return
    
    # 运行快速测试
    print("运行快速测试...")
    await solution.run_quick_test()
    
    # 启动持续监控
    print("启动持续监控服务...")
    print(f"Web界面: http://localhost:{solution.config.web_port}")
    print("按 Ctrl+C 停止监控")
    
    try:
        await solution.run_continuous_monitoring()
    except KeyboardInterrupt:
        print("\n收到中断信号，正在关闭...")
    finally:
        print("系统已关闭")

if __name__ == "__main__":
    asyncio.run(main())