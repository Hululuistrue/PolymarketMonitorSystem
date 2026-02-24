#!/usr/bin/env python3
"""
Polymarket 监控系统 - 方案A简化版
模拟系统 + Telegram警报（无数据库/Web界面）
"""

import asyncio
import logging
import time
from datetime import datetime
import sys
import os
import signal

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('polymarket_simple.log')
    ]
)
logger = logging.getLogger(__name__)

class SimpleTelegramNotifier:
    """简单的Telegram通知器"""
    
    def __init__(self, bot_token=None, chat_id=None):
        self.bot_token = bot_token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')
        self.enabled = bool(self.bot_token and self.chat_id)
        
    async def send_message(self, text):
        """发送消息到Telegram"""
        if not self.enabled:
            logger.warning("Telegram未配置，跳过发送")
            return False
            
        try:
            import aiohttp
            
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": "HTML"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Telegram消息发送成功: {text[:50]}...")
                        return True
                    else:
                        logger.error(f"Telegram发送失败: {response.status}")
                        return False
        except Exception as e:
            logger.error(f"Telegram发送异常: {e}")
            return False
    
    async def send_alert(self, alert_data):
        """发送警报"""
        alert_type = alert_data.get('type', 'unknown')
        market_title = alert_data.get('market_title', '未知市场')
        message = alert_data.get('message', '')
        severity = alert_data.get('severity', 'info')
        
        # 根据严重程度选择emoji
        emoji_map = {
            'critical': '🔴',
            'high': '🟠', 
            'medium': '🟡',
            'low': '🟢',
            'info': 'ℹ️'
        }
        emoji = emoji_map.get(severity, 'ℹ️')
        
        text = f"{emoji} <b>Polymarket警报</b>\n"
        text += f"类型: {alert_type}\n"
        text += f"市场: {market_title}\n"
        text += f"消息: {message}\n"
        text += f"时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
        
        return await self.send_message(text)

class SimpleMarketFetcher:
    """简单的市场数据获取器"""
    
    def __init__(self):
        self.cycle_count = 0
        
    def generate_mock_markets(self):
        """生成模拟市场数据"""
        current_time = datetime.now()
        time_factor = current_time.minute % 10  # 每10分钟一个周期
        
        tech_markets = [
            {
                "id": "tech_001",
                "question": "Anthropic是否会在2月底前发布超越GPT-5的模型？",
                "volume": 1250000 + time_factor * 50000,
                "probability": 0.95 + time_factor * 0.01,
                "trend": "up" if time_factor < 5 else "down",
                "category": "tech"
            },
            {
                "id": "tech_002", 
                "question": "比特币价格是否会在3月底前突破10万美元？",
                "volume": 2020000 + time_factor * 100000,
                "probability": 0.45 - time_factor * 0.005,
                "trend": "down",
                "category": "tech"
            },
            {
                "id": "tech_003",
                "question": "英伟达Q1财报是否会超过预期？",
                "volume": 890000 + time_factor * 30000,
                "probability": 0.78 - time_factor * 0.005,
                "trend": "stable",
                "category": "tech"
            },
            {
                "id": "tech_004",
                "question": "特斯拉FSD V13是否会在3月前获得监管批准？",
                "volume": 540000 + time_factor * 20000,
                "probability": 0.62 + time_factor * 0.008,
                "trend": "up",
                "category": "tech"
            },
            {
                "id": "tech_005",
                "question": "OpenAI是否会在3月发布GPT-5.5？",
                "volume": 1120000 + time_factor * 40000,
                "probability": 0.68 + time_factor * 0.006,
                "trend": "up",
                "category": "tech"
            }
        ]
        
        politics_markets = [
            {
                "id": "politics_001",
                "question": "JD Vance是否会在2028年共和党初选中领先？",
                "volume": 3330000 + time_factor * 150000,
                "probability": 0.23 + time_factor * 0.004,
                "trend": "up",
                "category": "politics"
            },
            {
                "id": "politics_002",
                "question": "美联储是否会在3月会议上降息？",
                "volume": 1520000 + time_factor * 80000,
                "probability": 0.35 - time_factor * 0.003,
                "trend": "down",
                "category": "politics"
            },
            {
                "id": "politics_003",
                "question": "美国是否会在3月7日前对伊朗采取军事行动？",
                "volume": 940000 + time_factor * 40000,
                "probability": 0.35 + time_factor * 0.002,
                "trend": "stable",
                "category": "politics"
            },
            {
                "id": "politics_004",
                "question": "特朗普是否会在2028年再次参选总统？",
                "volume": 1870000 + time_factor * 90000,
                "probability": 0.82 + time_factor * 0.005,
                "trend": "up",
                "category": "politics"
            },
            {
                "id": "politics_005",
                "question": "中国是否会在2026年放宽AI监管？",
                "volume": 760000 + time_factor * 30000,
                "probability": 0.41 + time_factor * 0.007,
                "trend": "up",
                "category": "politics"
            }
        ]
        
        return tech_markets + politics_markets

class SimpleMonitor:
    """简单的监控器"""
    
    def __init__(self, telegram_notifier):
        self.telegram_notifier = telegram_notifier
        self.fetcher = SimpleMarketFetcher()
        self.last_alerts = []
        
    def analyze_markets(self, markets):
        """分析市场数据，生成警报"""
        alerts = []
        
        for market in markets:
            # 检查概率极高
            if market['probability'] > 0.90:
                alerts.append({
                    'type': 'high_probability',
                    'market_title': market['question'],
                    'message': f"概率极高: {market['probability']*100:.1f}%",
                    'severity': 'medium',
                    'market_data': market
                })
            
            # 检查交易量激增
            if market['volume'] > 1500000:  # 超过150万美元
                alerts.append({
                    'type': 'volume_surge',
                    'market_title': market['question'],
                    'message': f"交易量激增: ${market['volume']:,}",
                    'severity': 'high',
                    'market_data': market
                })
            
            # 检查极端概率
            if market['probability'] < 0.20:
                alerts.append({
                    'type': 'extreme_probability',
                    'market_title': market['question'],
                    'message': f"概率极低: {market['probability']*100:.1f}%",
                    'severity': 'medium',
                    'market_data': market
                })
        
        return alerts
    
    async def run_monitoring_cycle(self):
        """运行监控周期"""
        self.cycle_count = getattr(self, 'cycle_count', 0) + 1
        
        logger.info(f"=== 监控周期 #{self.cycle_count} ===")
        
        # 1. 获取市场数据
        markets = self.fetcher.generate_mock_markets()
        logger.info(f"获取了 {len(markets)} 个市场数据")
        
        # 2. 分析市场
        alerts = self.analyze_markets(markets)
        logger.info(f"生成了 {len(alerts)} 个警报")
        
        # 3. 发送新警报
        new_alerts = []
        for alert in alerts:
            alert_id = f"{alert['type']}_{alert['market_title']}"
            if alert_id not in self.last_alerts:
                new_alerts.append(alert)
                self.last_alerts.append(alert_id)
        
        # 只保留最近20个警报ID
        self.last_alerts = self.last_alerts[-20:]
        
        # 4. 发送Telegram警报
        sent_count = 0
        for alert in new_alerts:
            success = await self.telegram_notifier.send_alert(alert)
            if success:
                sent_count += 1
        
        # 5. 生成报告
        total_volume = sum(m['volume'] for m in markets)
        tech_count = len([m for m in markets if m['category'] == 'tech'])
        politics_count = len([m for m in markets if m['category'] == 'politics'])
        
        report = {
            'cycle': self.cycle_count,
            'total_markets': len(markets),
            'tech_markets': tech_count,
            'politics_markets': politics_count,
            'total_volume': total_volume,
            'alerts_generated': len(alerts),
            'alerts_sent': sent_count,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"报告: {report['total_markets']}市场, ${report['total_volume']:,}交易量, {report['alerts_sent']}警报已发送")
        
        return report

class SolutionASimple:
    """方案A简化版主程序"""
    
    def __init__(self):
        self.running = False
        self.telegram_notifier = SimpleTelegramNotifier()
        self.monitor = SimpleMonitor(self.telegram_notifier)
        
        logger.info("方案A简化版初始化完成")
        
    async def run_continuous_monitoring(self, interval_seconds=300):
        """持续监控"""
        self.running = True
        
        # 设置信号处理
        def signal_handler(signum, frame):
            logger.info("收到停止信号，正在关闭...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info(f"开始持续监控，间隔: {interval_seconds}秒")
        
        # 发送启动通知
        if self.telegram_notifier.enabled:
            await self.telegram_notifier.send_message(
                f"🚀 <b>Polymarket监控系统已启动</b>\n"
                f"时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
                f"模式: 模拟系统 + Telegram警报\n"
                f"监控间隔: {interval_seconds}秒"
            )
        
        cycle_count = 0
        
        while self.running:
            try:
                cycle_count += 1
                start_time = time.time()
                
                # 运行监控周期
                report = await self.monitor.run_monitoring_cycle()
                
                # 计算下次运行时间
                elapsed = time.time() - start_time
                sleep_time = max(60, interval_seconds - elapsed)
                
                logger.info(f"周期完成，等待 {sleep_time:.0f} 秒后继续...")
                
                # 每5个周期发送一次摘要
                if cycle_count % 5 == 0 and self.telegram_notifier.enabled:
                    await self.telegram_notifier.send_message(
                        f"📊 <b>Polymarket监控摘要</b>\n"
                        f"周期: #{cycle_count}\n"
                        f"总市场: {report['total_markets']}\n"
                        f"总交易量: ${report['total_volume']:,}\n"
                        f"累计警报: {report['alerts_sent']}\n"
                        f"运行时间: {elapsed:.1f}秒"
                    )
                
                await asyncio.sleep(sleep_time)
                
            except asyncio.CancelledError:
                logger.info("监控任务被取消")
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(60)
        
        # 发送停止通知
        if self.telegram_notifier.enabled:
            await self.telegram_notifier.send_message(
                f"🛑 <b>Polymarket监控系统已停止</b>\n"
                f"时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
                f"总运行周期: {cycle_count}"
            )
        
        logger.info("监控服务已停止")
    
    async def run_test(self):
        """运行测试"""
        logger.info("运行系统测试...")
        
        # 测试Telegram连接
        if self.telegram_notifier.enabled:
            test_result = await self.telegram_notifier.send_message(
                "🔧 <b>Polymarket监控系统测试</b>\n"
                "这是一条测试消息，确认Telegram连接正常。\n"
                f"时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
            )
            if test_result:
                logger.info("Telegram测试成功")
            else:
                logger.warning("Telegram测试失败")
        else:
            logger.warning("Telegram未配置，跳过测试")
        
        # 运行一次监控周期
        report = await self.monitor.run_monitoring_cycle()
        
        logger.info("=== 测试结果 ===")
        logger.info(f"市场数据: {report['total_markets']}个")
        logger.info(f"交易量: ${report['total_volume']:,}")
        logger.info(f"警报: {report['alerts_generated']}生成, {report['alerts_sent']}发送")
        
        return True

async def main():
    """主函数"""
    print("=" * 60)
    print("Polymarket 监控系统 - 方案A简化版")
    print("模拟系统 + Telegram警报")
    print("=" * 60)
    
    # 检查Telegram配置
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    if not bot_token or not chat_id:
        print("⚠️  警告: Telegram配置缺失")
        print("请设置环境变量:")
        print("  export TELEGRAM_BOT_TOKEN='你的机器人token'")
        print("  export TELEGRAM_CHAT_ID='你的聊天ID'")
        print("或者直接在代码中配置")
        print("警报功能将受限，但监控仍会运行")
    
    solution = SolutionASimple()
    
    # 运行测试
    print("运行系统测试...")
    await solution.run_test()
    
    # 启动持续监控
    print("\n" + "=" * 60)
    print("启动持续监控服务...")
    print("监控间隔: 5分钟")
    print("按 Ctrl+C 停止监控")
    print("=" * 60)
    
    try:
        await solution.run_continuous_monitoring(interval_seconds=300)
    except KeyboardInterrupt:
        print("\n收到中断信号，正在关闭...")
    finally:
        print("系统已关闭")

if __name__ == "__main__":
    asyncio.run(main())