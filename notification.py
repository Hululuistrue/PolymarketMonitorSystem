"""
通知模块 - 发送警报和状态报告
"""

import asyncio
import aiohttp
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional
import logging

from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NotificationManager:
    """通知管理器"""
    
    def __init__(self):
        self.telegram_bot_token = config.NOTIFICATION_CONFIG["telegram_bot_token"]
        self.telegram_chat_id = config.NOTIFICATION_CONFIG["telegram_chat_id"]
        self.enable_email = config.NOTIFICATION_CONFIG["enable_email"]
        self.email_config = {
            "smtp_server": config.NOTIFICATION_CONFIG["email_smtp_server"],
            "from_email": config.NOTIFICATION_CONFIG["email_from"],
            "to_email": config.NOTIFICATION_CONFIG["email_to"],
        }
        self.session = None
        self.is_enabled = False
        
    def initialize(self) -> bool:
        """初始化通知管理器"""
        try:
            # 检查Telegram配置
            if self.telegram_bot_token and self.telegram_chat_id:
                logger.info("Telegram通知已启用")
                self.is_enabled = True
            else:
                logger.warning("Telegram通知未配置，请设置TELEGRAM_BOT_TOKEN和TELEGRAM_CHAT_ID环境变量")
            
            # 检查邮件配置
            if self.enable_email:
                if all(self.email_config.values()):
                    logger.info("邮件通知已启用")
                    self.is_enabled = True
                else:
                    logger.warning("邮件通知配置不完整")
            
            if not self.is_enabled:
                logger.warning("所有通知功能均未启用")
            
            return self.is_enabled
            
        except Exception as e:
            logger.error(f"初始化通知管理器失败: {e}")
            return False
    
    def is_enabled(self) -> bool:
        """检查通知是否启用"""
        return self.is_enabled
    
    async def send_alert(self, alert: Dict):
        """发送警报通知"""
        try:
            # 格式化警报消息
            message = self._format_alert_message(alert)
            
            # 发送Telegram通知
            if self.telegram_bot_token and self.telegram_chat_id:
                await self._send_telegram_message(message)
            
            # 发送邮件通知（仅高严重性警报）
            if self.enable_email and alert.get("severity") == "high":
                await self._send_email_alert(alert, message)
            
            logger.info(f"警报通知已发送: {alert.get('type')}")
            
        except Exception as e:
            logger.error(f"发送警报通知失败: {e}")
    
    async def send_status_report(self, status_message: str):
        """发送状态报告"""
        try:
            # 发送Telegram状态报告
            if self.telegram_bot_token and self.telegram_chat_id:
                await self._send_telegram_message(status_message)
            
            logger.info("状态报告已发送")
            
        except Exception as e:
            logger.error(f"发送状态报告失败: {e}")
    
    def _format_alert_message(self, alert: Dict) -> str:
        """格式化警报消息"""
        alert_type = alert.get("type", "unknown")
        severity = alert.get("severity", "medium")
        market_question = alert.get("question", "Unknown Market")
        message = alert.get("message", "")
        
        # 根据严重性选择emoji
        if severity == "high":
            emoji = "🚨"
        elif severity == "medium":
            emoji = "⚠️"
        else:
            emoji = "ℹ️"
        
        # 根据警报类型选择标题
        if alert_type == "volume_surge":
            title = "交易量激增"
        elif alert_type == "low_liquidity":
            title = "流动性不足"
        elif alert_type == "price_change":
            title = "价格异常波动"
        else:
            title = "市场警报"
        
        formatted_message = (
            f"{emoji} **{title}**\n"
            f"严重性: {severity.upper()}\n"
            f"市场: {market_question}\n"
            f"详情: {message}\n"
            f"时间: {alert.get('timestamp', 'N/A')}"
        )
        
        return formatted_message
    
    async def _send_telegram_message(self, message: str):
        """发送Telegram消息"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            
            payload = {
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            }
            
            async with self.session.post(url, json=payload) as response:
                if response.status != 200:
                    response_text = await response.text()
                    logger.error(f"Telegram发送失败: {response.status} - {response_text}")
                else:
                    logger.debug("Telegram消息发送成功")
                    
        except Exception as e:
            logger.error(f"发送Telegram消息失败: {e}")
    
    async def _send_email_alert(self, alert: Dict, message: str):
        """发送邮件警报"""
        try:
            if not all(self.email_config.values()):
                logger.warning("邮件配置不完整，跳过邮件发送")
                return
            
            # 创建邮件
            msg = MIMEMultipart()
            msg["From"] = self.email_config["from_email"]
            msg["To"] = self.email_config["to_email"]
            msg["Subject"] = f"Polymarket警报: {alert.get('type', 'Unknown')} - {alert.get('severity', 'medium').upper()}"
            
            # 邮件正文
            body = f"""
            Polymarket监控系统警报
            
            警报类型: {alert.get('type', 'Unknown')}
            严重性: {alert.get('severity', 'medium').upper()}
            市场: {alert.get('question', 'Unknown Market')}
            消息: {alert.get('message', 'No message')}
            
            原始数据:
            {alert}
            
            时间: {alert.get('timestamp', 'N/A')}
            """
            
            msg.attach(MIMEText(body, "plain"))
            
            # 发送邮件
            with smtplib.SMTP(self.email_config["smtp_server"], 587) as server:
                server.starttls()
                # 如果需要认证，这里添加登录代码
                server.send_message(msg)
            
            logger.debug("邮件警报发送成功")
            
        except Exception as e:
            logger.error(f"发送邮件警报失败: {e}")
    
    async def send_custom_message(self, message: str, channel: str = "telegram"):
        """发送自定义消息"""
        try:
            if channel == "telegram":
                if self.telegram_bot_token and self.telegram_chat_id:
                    await self._send_telegram_message(message)
                    return True
                else:
                    logger.warning("Telegram未配置")
                    return False
            else:
                logger.warning(f"不支持的频道: {channel}")
                return False
                
        except Exception as e:
            logger.error(f"发送自定义消息失败: {e}")
            return False
    
    async def shutdown(self):
        """关闭通知管理器"""
        try:
            if self.session:
                await self.session.close()
                self.session = None
            
            logger.info("通知管理器已关闭")
            
        except Exception as e:
            logger.error(f"关闭通知管理器失败: {e}")