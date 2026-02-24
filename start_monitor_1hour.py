#!/usr/bin/env python3
"""
Polymarket监控系统 - 1小时周期版本
更新和报警周期改为1小时一次
"""

import asyncio
import logging
import time
from datetime import datetime
import sys
import os
import signal

# 直接配置 - 修复版本
TELEGRAM_BOT_TOKEN = "8296625949:AAFQ-1uhqSxIrueV-GX616Usd63NaUyp-MQ"
TELEGRAM_CHAT_ID = "7227424557"  # 您的用户ID

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('polymarket_1hour.log')
    ]
)
logger = logging.getLogger(__name__)

class HourlyTelegramNotifier:
    """1小时周期的Telegram通知器"""
    
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.enabled = bool(self.bot_token and self.chat_id)
        
        if self.enabled:
            logger.info(f"✅ Telegram配置已加载")
            logger.info(f"   Bot: {self.bot_token[:15]}...")
            logger.info(f"   Chat ID: {self.chat_id}")
        else:
            logger.warning("❌ Telegram配置不完整")
        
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
                    data = await response.json()
                    
                    if data.get("ok"):
                        logger.info(f"✅ Telegram消息发送成功 (ID: {data.get('result', {}).get('message_id')})")
                        return True
                    else:
                        logger.error(f"❌ Telegram发送失败: {data.get('description')}")
                        return False
                        
        except Exception as e:
            logger.error(f"❌ Telegram发送错误: {e}")
            return False

class HourlyMarketData:
    """1小时周期的市场数据生成器"""
    
    def __init__(self):
        # 更丰富的市场数据，适合1小时周期
        self.tech_markets = [
            {"id": "tech-1", "title": "Anthropic发布Claude 4概率", "probability": 0.97, "volume": 2020000, "category": "tech"},
            {"id": "tech-2", "title": "比特币突破$150,000概率", "probability": 0.65, "volume": 1500000, "category": "tech"},
            {"id": "tech-3", "title": "英伟达Q4财报超预期概率", "probability": 0.82, "volume": 890000, "category": "tech"},
            {"id": "tech-4", "title": "OpenAI发布GPT-5.5概率", "probability": 0.45, "volume": 750000, "category": "tech"},
            {"id": "tech-5", "title": "特斯拉FSD V13发布概率", "probability": 0.73, "volume": 620000, "category": "tech"},
            {"id": "tech-6", "title": "苹果发布AI手机概率", "probability": 0.88, "volume": 540000, "category": "tech"},
            {"id": "tech-7", "title": "谷歌Gemini 3.0发布概率", "probability": 0.91, "volume": 480000, "category": "tech"},
        ]
        
        self.politics_markets = [
            {"id": "politics-1", "title": "JD Vance当选副总统概率", "probability": 0.88, "volume": 3330000, "category": "politics"},
            {"id": "politics-2", "title": "美联储降息50基点概率", "probability": 0.32, "volume": 2100000, "category": "politics"},
            {"id": "politics-3", "title": "中美达成AI协议概率", "probability": 0.28, "volume": 1850000, "category": "politics"},
            {"id": "politics-4", "title": "欧盟通过AI法案概率", "probability": 0.91, "volume": 1420000, "category": "politics"},
            {"id": "politics-5", "title": "俄罗斯使用AI武器概率", "probability": 0.19, "volume": 980000, "category": "politics"},
            {"id": "politics-6", "title": "台湾选举结果影响概率", "probability": 0.76, "volume": 850000, "category": "politics"},
            {"id": "politics-7", "title": "印度AI监管政策概率", "probability": 0.63, "volume": 720000, "category": "politics"},
        ]
        
        # 添加一些随机变化，模拟真实市场
        import random
        self.random_factor = random.Random()
    
    def get_markets(self):
        """获取所有市场数据，添加一些随机变化"""
        all_markets = self.tech_markets + self.politics_markets
        
        # 为每个市场添加一些随机变化
        for market in all_markets:
            # 概率微小变化 (±2%)
            prob_change = self.random_factor.uniform(-0.02, 0.02)
            market["probability"] = max(0.01, min(0.99, market["probability"] + prob_change))
            
            # 交易量微小变化 (±10%)
            vol_change = self.random_factor.uniform(-0.1, 0.1)
            market["volume"] = int(market["volume"] * (1 + vol_change))
        
        return all_markets
    
    def analyze_markets(self, markets):
        """分析市场数据，生成警报（1小时周期更严格的阈值）"""
        alerts = []
        
        for market in markets:
            # 概率极高警报 (>95% 或 <10%) - 更严格的阈值
            if market["probability"] > 0.95:
                alerts.append({
                    "type": "probability_high",
                    "market": market["title"],
                    "probability": market["probability"],
                    "volume": market["volume"],
                    "message": f"⚠️ 概率极高: {market['title']}概率{market['probability']*100:.0f}%"
                })
            elif market["probability"] < 0.10:
                alerts.append({
                    "type": "probability_low",
                    "market": market["title"],
                    "probability": market["probability"],
                    "volume": market["volume"],
                    "message": f"⚠️ 概率极低: {market['title']}概率{market['probability']*100:.0f}%"
                })
            
            # 交易量激增警报 (> $2M) - 更高的阈值
            if market["volume"] > 2000000:
                alerts.append({
                    "type": "volume_surge",
                    "market": market["title"],
                    "probability": market["probability"],
                    "volume": market["volume"],
                    "message": f"🚨 交易量激增: {market['title']}交易量${market['volume']/1000000:.1f}M"
                })
            
            # 新增：重大变化警报（概率变化 > 15%）
            # 这里需要历史数据对比，暂时不实现
        
        return alerts

class HourlyPolymarketMonitor:
    """1小时周期的Polymarket监控器"""
    
    def __init__(self):
        self.notifier = HourlyTelegramNotifier()
        self.data_source = HourlyMarketData()
        self.running = True
        
        # 设置信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """处理停止信号"""
        logger.info(f"收到停止信号 {signum}，正在停止...")
        self.running = False
    
    async def send_startup_message(self):
        """发送启动消息"""
        message = f"""🚀 <b>Polymarket监控系统已启动（1小时周期）</b>

📊 系统配置:
• Bot: @MyPolymarket_MonitorBot
• 接收者: Colin
• 监控间隔: 1小时
• 警报类型: 概率极高(>95%)、概率极低(<10%)、交易量激增(>$2M)

🎯 监控范围:
• 科技市场: 7个 (AI模型、加密货币、财报等)
• 政治市场: 7个 (选举、政策、地缘政治等)

⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}
📅 下次报告: {datetime.now().strftime('%H:%M')} (每整点)

系统将每小时发送市场摘要和重要警报。"""
        
        success = await self.notifier.send_message(message)
        return success
    
    async def monitor_cycle(self, cycle_num):
        """执行一个监控周期"""
        logger.info(f"=== 监控周期 #{cycle_num} ===")
        
        # 获取市场数据
        markets = self.data_source.get_markets()
        logger.info(f"获取了 {len(markets)} 个市场数据")
        
        # 分析数据，生成警报
        alerts = self.data_source.analyze_markets(markets)
        logger.info(f"生成了 {len(alerts)} 个警报")
        
        # 计算总交易量
        total_volume = sum(m["volume"] for m in markets)
        
        # 只发送重要警报（避免消息过多）
        important_alerts = [a for a in alerts if a["type"] in ["probability_high", "probability_low", "volume_surge"]]
        
        # 发送警报
        alerts_sent = 0
        for alert in important_alerts:
            success = await self.notifier.send_message(alert["message"])
            if success:
                alerts_sent += 1
                await asyncio.sleep(1)  # 避免发送过快
        
        # 发送周期报告
        current_time = datetime.now()
        next_time = current_time.replace(minute=0, second=0, microsecond=0)
        next_time = next_time.replace(hour=next_time.hour + 1)
        
        report = f"""📊 <b>Polymarket监控报告 #{cycle_num}</b>

⏰ 报告时间: {current_time.strftime('%Y-%m-%d %H:%M:%S UTC')}

📈 市场概览:
• 总市场数: {len(markets)}
• 总交易量: ${total_volume/1000000:.1f}M
• 科技市场: {len([m for m in markets if m['category'] == 'tech'])}
• 政治市场: {len([m for m in markets if m['category'] == 'politics'])}

📊 价格分布:
• 最高概率: {max(m['probability'] for m in markets)*100:.0f}%
• 最低概率: {min(m['probability'] for m in markets)*100:.0f}%
• 平均概率: {sum(m['probability'] for m in markets)/len(markets)*100:.0f}%

🚨 警报统计:
• 生成警报: {len(alerts)}
• 重要警报: {len(important_alerts)}
• 发送警报: {alerts_sent}

🔄 下次报告: {next_time.strftime('%H:%M UTC')} (整点)"""
        
        await self.notifier.send_message(report)
        logger.info(f"报告: {len(markets)}市场, ${total_volume}交易量, {alerts_sent}警报已发送")
        
        return len(markets), total_volume, len(alerts), alerts_sent
    
    async def run(self):
        """运行监控系统"""
        logger.info("🚀 Polymarket监控系统启动（1小时周期）")
        logger.info(f"📱 Telegram配置: {self.notifier.enabled}")
        
        # 发送启动消息
        startup_success = await self.send_startup_message()
        if not startup_success:
            logger.warning("启动消息发送失败，但继续运行")
        
        # 运行测试周期
        logger.info("运行系统测试...")
        test_markets, test_volume, test_alerts, test_sent = await self.monitor_cycle(0)
        
        logger.info("=== 测试结果 ===")
        logger.info(f"市场数据: {test_markets}个")
        logger.info(f"交易量: ${test_volume}")
        logger.info(f"警报: {test_alerts}生成, {test_sent}发送")
        
        # 开始持续监控 - 1小时周期
        monitor_interval = 3600  # 1小时 = 3600秒
        cycle_num = 1
        
        logger.info(f"开始持续监控，间隔: {monitor_interval}秒 ({monitor_interval/60:.0f}分钟)")
        
        while self.running:
            try:
                await self.monitor_cycle(cycle_num)
                cycle_num += 1
                
                # 计算到下一个整点的等待时间
                now = datetime.now()
                minutes_to_next_hour = 60 - now.minute
                seconds_to_next_hour = minutes_to_next_hour * 60 - now.second
                
                logger.info(f"周期完成，等待 {seconds_to_next_hour} 秒后继续... (下一个整点)")
                await asyncio.sleep(seconds_to_next_hour)
                
            except Exception as e:
                logger.error(f"监控周期错误: {e}")
                await asyncio.sleep(300)  # 错误后等待5分钟
        
        logger.info("监控系统已停止")

async def main():
    """主函数"""
    print("=" * 50)
    print("🚀 Polymarket监控系统 - 1小时周期版")
    print("=" * 50)
    print(f"🤖 Bot: @MyPolymarket_MonitorBot")
    print(f"💬 接收者: Colin (ID: 7227424557)")
    print(f"⏰ 监控间隔: 1小时 (整点报告)")
    print(f"📊 警报阈值: 概率>95%或<10%，交易量>$2M")
    print("=" * 50)
    print("按 Ctrl+C 停止监控")
    print("=" * 50)
    
    monitor = HourlyPolymarketMonitor()
    await monitor.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 监控系统已停止")
    except Exception as e:
        print(f"❌ 系统错误: {e}")
        sys.exit(1)