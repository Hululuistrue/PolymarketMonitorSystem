#!/usr/bin/env python3
"""
Polymarket简易监控系统 - 快速启动版
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime
from typing import Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimplePolymarketMonitor:
    """简易Polymarket监控器"""
    
    def __init__(self):
        self.session = None
        self.tech_markets = []
        self.politics_markets = []
        self.alerts = []
        
    async def init(self):
        """初始化"""
        self.session = aiohttp.ClientSession()
        logger.info("监控系统初始化完成")
        
    async def fetch_markets(self):
        """获取市场数据（模拟）"""
        logger.info("获取市场数据...")
        
        # 模拟科技类市场数据
        self.tech_markets = [
            {
                "id": "tech_001",
                "question": "Anthropic是否会在2月底前发布超越GPT-5的模型？",
                "volume": 1250000,
                "probability": 0.95,
                "trend": "up",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "tech_002", 
                "question": "英伟达Q1财报是否会超过预期？",
                "volume": 890000,
                "probability": 0.78,
                "trend": "up",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "tech_003",
                "question": "特斯拉FSD V13是否会在3月前获得监管批准？",
                "volume": 540000,
                "probability": 0.62,
                "trend": "stable",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "tech_004",
                "question": "比特币价格是否会在3月底前突破10万美元？",
                "volume": 2100000,
                "probability": 0.45,
                "trend": "down",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "tech_005",
                "question": "量子计算是否会在2026年实现商业突破？",
                "volume": 320000,
                "probability": 0.28,
                "trend": "up",
                "last_updated": datetime.now().isoformat()
            }
        ]
        
        # 模拟政治类市场数据
        self.politics_markets = [
            {
                "id": "politics_001",
                "question": "JD Vance是否会在2028年共和党初选中领先？",
                "volume": 3170000,
                "probability": 0.23,
                "trend": "up",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "politics_002",
                "question": "美联储是否会在3月会议上降息？",
                "volume": 1540000,
                "probability": 0.35,
                "trend": "down",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "politics_003",
                "question": "美国是否会在3月7日前对伊朗采取军事行动？",
                "volume": 890000,
                "probability": 0.35,
                "trend": "stable",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "politics_004",
                "question": "AI监管法案是否会在2026年通过？",
                "volume": 430000,
                "probability": 0.68,
                "trend": "up",
                "last_updated": datetime.now().isoformat()
            },
            {
                "id": "politics_005",
                "question": "台海局势是否会在2026年升级？",
                "volume": 760000,
                "probability": 0.42,
                "trend": "stable",
                "last_updated": datetime.now().isoformat()
            }
        ]
        
        logger.info(f"获取了 {len(self.tech_markets)} 个科技市场和 {len(self.politics_markets)} 个政治市场")
        return True
        
    def analyze_markets(self):
        """分析市场数据"""
        logger.info("分析市场数据...")
        
        # 检查异常波动
        self.alerts = []
        
        # 检查交易量激增
        for market in self.tech_markets + self.politics_markets:
            if market["volume"] > 1000000:  # 超过100万美元
                self.alerts.append({
                    "type": "volume_surge",
                    "market": market["question"],
                    "volume": f"${market['volume']:,}",
                    "severity": "high",
                    "time": datetime.now().isoformat()
                })
            
            # 检查概率极端值
            if market["probability"] > 0.9 or market["probability"] < 0.1:
                self.alerts.append({
                    "type": "extreme_probability",
                    "market": market["question"],
                    "probability": f"{market['probability']*100:.1f}%",
                    "severity": "medium",
                    "time": datetime.now().isoformat()
                })
        
        logger.info(f"生成了 {len(self.alerts)} 个警报")
        
    def generate_report(self) -> Dict:
        """生成监控报告"""
        total_volume = sum(m["volume"] for m in self.tech_markets + self.politics_markets)
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_markets": len(self.tech_markets) + len(self.politics_markets),
                "tech_markets": len(self.tech_markets),
                "politics_markets": len(self.politics_markets),
                "total_volume": f"${total_volume:,}",
                "alerts_count": len(self.alerts),
            },
            "tech_markets": self.tech_markets,
            "politics_markets": self.politics_markets,
            "alerts": self.alerts,
            "top_tech_markets": sorted(self.tech_markets, key=lambda x: x["volume"], reverse=True)[:3],
            "top_politics_markets": sorted(self.politics_markets, key=lambda x: x["volume"], reverse=True)[:3],
        }
        
        return report
        
    def print_report(self, report: Dict):
        """打印监控报告"""
        print("\n" + "="*60)
        print("POLYMARKET 实时监控报告")
        print("="*60)
        print(f"时间: {report['timestamp']}")
        print(f"总市场数: {report['summary']['total_markets']}")
        print(f"科技市场: {report['summary']['tech_markets']}")
        print(f"政治市场: {report['summary']['politics_markets']}")
        print(f"总交易量: {report['summary']['total_volume']}")
        print(f"警报数量: {report['summary']['alerts_count']}")
        
        print("\n🔬 科技类热门市场:")
        for i, market in enumerate(report["top_tech_markets"], 1):
            print(f"  {i}. {market['question']}")
            print(f"     交易量: ${market['volume']:,} | 概率: {market['probability']*100:.1f}% | 趋势: {market['trend']}")
        
        print("\n🏛️ 政治类热门市场:")
        for i, market in enumerate(report["top_politics_markets"], 1):
            print(f"  {i}. {market['question']}")
            print(f"     交易量: ${market['volume']:,} | 概率: {market['probability']*100:.1f}% | 趋势: {market['trend']}")
        
        if report["alerts"]:
            print("\n🚨 警报:")
            for alert in report["alerts"]:
                print(f"  ⚠️ [{alert['severity'].upper()}] {alert['type']}: {alert['market']}")
                print(f"     详情: {alert.get('volume', alert.get('probability', ''))}")
        
        print("\n" + "="*60)
        
    async def run_monitoring_cycle(self):
        """运行监控周期"""
        await self.fetch_markets()
        self.analyze_markets()
        report = self.generate_report()
        self.print_report(report)
        
    async def continuous_monitor(self, interval_seconds: int = 60):
        """持续监控"""
        logger.info(f"开始持续监控，间隔: {interval_seconds}秒")
        
        try:
            while True:
                await self.run_monitoring_cycle()
                logger.info(f"等待 {interval_seconds} 秒后更新...")
                await asyncio.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            logger.info("监控停止")
        finally:
            if self.session:
                await self.session.close()

async def main():
    """主函数"""
    monitor = SimplePolymarketMonitor()
    await monitor.init()
    
    print("\n🚀 Polymarket简易监控系统启动")
    print("📊 监控重点: 科技类 + 政治类市场")
    print("⏱️ 更新频率: 每分钟")
    print("🔔 警报类型: 交易量激增 + 极端概率")
    
    # 运行一次测试
    await monitor.run_monitoring_cycle()
    
    # 询问是否持续监控
    response = input("\n是否开始持续监控？(y/n): ")
    if response.lower() == 'y':
        await monitor.continuous_monitor(60)
    else:
        print("监控结束")

if __name__ == "__main__":
    asyncio.run(main())