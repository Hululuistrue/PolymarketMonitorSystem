#!/usr/bin/env python3
"""
Polymarket快速监控系统 - 无依赖版本
"""

import time
import json
from datetime import datetime
from typing import Dict, List

class QuickPolymarketMonitor:
    """快速Polymarket监控器"""
    
    def __init__(self):
        self.tech_markets = []
        self.politics_markets = []
        self.alerts = []
        self.cycle_count = 0
        
    def fetch_markets(self):
        """获取市场数据（模拟）"""
        print("📡 获取市场数据...")
        
        # 模拟实时数据（带时间戳变化）
        current_time = datetime.now()
        time_factor = current_time.minute % 10  # 每10分钟一个周期
        
        self.tech_markets = [
            {
                "id": "tech_001",
                "question": "Anthropic是否会在2月底前发布超越GPT-5的模型？",
                "volume": 1250000 + time_factor * 50000,
                "probability": 0.95 + time_factor * 0.01,
                "trend": "up" if time_factor < 5 else "down",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "tech_002", 
                "question": "英伟达Q1财报是否会超过预期？",
                "volume": 890000 + time_factor * 30000,
                "probability": 0.78 - time_factor * 0.005,
                "trend": "stable",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "tech_003",
                "question": "特斯拉FSD V13是否会在3月前获得监管批准？",
                "volume": 540000 + time_factor * 20000,
                "probability": 0.62 + time_factor * 0.008,
                "trend": "up",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "tech_004",
                "question": "比特币价格是否会在3月底前突破10万美元？",
                "volume": 2100000 - time_factor * 40000,
                "probability": 0.45 + time_factor * 0.003,
                "trend": "up" if time_factor > 5 else "down",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "tech_005",
                "question": "量子计算是否会在2026年实现商业突破？",
                "volume": 320000 + time_factor * 15000,
                "probability": 0.28 + time_factor * 0.002,
                "trend": "up",
                "last_updated": current_time.isoformat()
            }
        ]
        
        self.politics_markets = [
            {
                "id": "politics_001",
                "question": "JD Vance是否会在2028年共和党初选中领先？",
                "volume": 3170000 + time_factor * 80000,
                "probability": 0.23 + time_factor * 0.004,
                "trend": "up",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "politics_002",
                "question": "美联储是否会在3月会议上降息？",
                "volume": 1540000 - time_factor * 20000,
                "probability": 0.35 - time_factor * 0.003,
                "trend": "down",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "politics_003",
                "question": "美国是否会在3月7日前对伊朗采取军事行动？",
                "volume": 890000 + time_factor * 25000,
                "probability": 0.35 + time_factor * 0.001,
                "trend": "stable",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "politics_004",
                "question": "AI监管法案是否会在2026年通过？",
                "volume": 430000 + time_factor * 18000,
                "probability": 0.68 + time_factor * 0.006,
                "trend": "up",
                "last_updated": current_time.isoformat()
            },
            {
                "id": "politics_005",
                "question": "台海局势是否会在2026年升级？",
                "volume": 760000 - time_factor * 12000,
                "probability": 0.42 - time_factor * 0.002,
                "trend": "down",
                "last_updated": current_time.isoformat()
            }
        ]
        
        print(f"✅ 获取了 {len(self.tech_markets)} 个科技市场和 {len(self.politics_markets)} 个政治市场")
        
    def analyze_markets(self):
        """分析市场数据"""
        print("🔍 分析市场数据...")
        
        self.alerts = []
        
        # 检查交易量激增
        for market in self.tech_markets + self.politics_markets:
            if market["volume"] > 1500000:  # 超过150万美元
                self.alerts.append({
                    "type": "🚀 交易量激增",
                    "market": market["question"],
                    "volume": f"${market['volume']:,}",
                    "severity": "高危",
                    "time": datetime.now().isoformat()
                })
            
            # 检查概率极端值
            if market["probability"] > 0.9:
                self.alerts.append({
                    "type": "📈 概率极高",
                    "market": market["question"],
                    "probability": f"{market['probability']*100:.1f}%",
                    "severity": "中危",
                    "time": datetime.now().isoformat()
                })
            elif market["probability"] < 0.2:
                self.alerts.append({
                    "type": "📉 概率极低", 
                    "market": market["question"],
                    "probability": f"{market['probability']*100:.1f}%",
                    "severity": "中危",
                    "time": datetime.now().isoformat()
                })
            
            # 检查趋势变化
            if market["trend"] == "down" and market["probability"] > 0.7:
                self.alerts.append({
                    "type": "⚠️ 高概率但趋势下降",
                    "market": market["question"],
                    "probability": f"{market['probability']*100:.1f}%",
                    "trend": market["trend"],
                    "severity": "低危",
                    "time": datetime.now().isoformat()
                })
        
        print(f"🔔 生成了 {len(self.alerts)} 个警报")
        
    def generate_report(self) -> Dict:
        """生成监控报告"""
        total_volume = sum(m["volume"] for m in self.tech_markets + self.politics_markets)
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "cycle": self.cycle_count,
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
        print("\n" + "="*70)
        print("🎯 POLYMARKET 实时监控报告")
        print("="*70)
        print(f"⏰ 时间: {report['timestamp']}")
        print(f"🔄 监控周期: #{report['cycle']}")
        print(f"📊 总市场数: {report['summary']['total_markets']} (科技: {report['summary']['tech_markets']}, 政治: {report['summary']['politics_markets']})")
        print(f"💰 总交易量: {report['summary']['total_volume']}")
        print(f"🔔 警报数量: {report['summary']['alerts_count']}")
        
        print("\n🔬 科技类热门市场 (按交易量):")
        for i, market in enumerate(report["top_tech_markets"], 1):
            prob_percent = market['probability'] * 100
            trend_emoji = "📈" if market['trend'] == 'up' else "📉" if market['trend'] == 'down' else "➡️"
            print(f"  {i}. {market['question']}")
            print(f"     💰 ${market['volume']:,} | 🎯 {prob_percent:.1f}% | {trend_emoji} {market['trend']}")
        
        print("\n🏛️ 政治类热门市场 (按交易量):")
        for i, market in enumerate(report["top_politics_markets"], 1):
            prob_percent = market['probability'] * 100
            trend_emoji = "📈" if market['trend'] == 'up' else "📉" if market['trend'] == 'down' else "➡️"
            print(f"  {i}. {market['question']}")
            print(f"     💰 ${market['volume']:,} | 🎯 {prob_percent:.1f}% | {trend_emoji} {market['trend']}")
        
        if report["alerts"]:
            print("\n🚨 实时警报:")
            for alert in report["alerts"]:
                severity_emoji = "🔴" if alert['severity'] == '高危' else "🟡" if alert['severity'] == '中危' else "🟢"
                print(f"  {severity_emoji} [{alert['severity']}] {alert['type']}")
                print(f"     📝 {alert['market']}")
                if 'volume' in alert:
                    print(f"     📊 {alert['volume']}")
                if 'probability' in alert:
                    print(f"     🎯 {alert['probability']}")
        
        print("\n" + "="*70)
        
    def run_monitoring_cycle(self):
        """运行监控周期"""
        self.cycle_count += 1
        self.fetch_markets()
        self.analyze_markets()
        report = self.generate_report()
        self.print_report(report)
        
    def continuous_monitor(self, interval_seconds: int = 30):
        """持续监控"""
        print(f"\n🚀 开始持续监控，间隔: {interval_seconds}秒")
        print("📊 监控重点: 科技类 + 政治类市场")
        print("🔔 警报类型: 交易量激增 + 极端概率 + 趋势异常")
        print("⏸️  按 Ctrl+C 停止监控\n")
        
        try:
            while True:
                self.run_monitoring_cycle()
                print(f"⏳ 等待 {interval_seconds} 秒后更新...\n")
                time.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            print("\n🛑 监控停止")
            print(f"📈 总共运行了 {self.cycle_count} 个监控周期")

def main():
    """主函数"""
    monitor = QuickPolymarketMonitor()
    
    # 运行一次测试
    monitor.run_monitoring_cycle()
    
    # 询问是否持续监控
    response = input("\n是否开始持续监控？(y/n): ")
    if response.lower() == 'y':
        monitor.continuous_monitor(30)
    else:
        print("监控结束")

if __name__ == "__main__":
    main()