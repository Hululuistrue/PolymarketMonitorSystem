"""
Web API - 提供REST API接口
"""

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import json
from datetime import datetime

from config import config
from monitor_service import get_monitor_service, start_monitor_service

# 创建FastAPI应用
app = FastAPI(
    title=config.WEB_CONFIG["title"],
    description="Polymarket实时监控系统API",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据模型
class MarketResponse(BaseModel):
    id: str
    question: str
    volume: float
    liquidity: float
    category: str
    is_tech: bool
    is_politics: bool
    popularity_score: float
    outcomes: List[Dict[str, Any]]
    last_updated: str

class AlertResponse(BaseModel):
    id: int
    market_id: str
    alert_type: str
    severity: str
    message: str
    data: Dict[str, Any]
    created_at: str
    acknowledged: bool

class SystemStatusResponse(BaseModel):
    is_running: bool
    last_update_time: Optional[str]
    market_count: int
    tech_count: int
    politics_count: int
    alert_count: int
    database_connected: bool
    redis_connected: bool
    notification_enabled: bool
    update_interval: int
    timestamp: str

class AnalysisResponse(BaseModel):
    total_markets: int
    total_volume: float
    tech_count: int
    politics_count: int
    top_markets: List[Dict[str, Any]]
    trending_categories: Dict[str, Any]
    alerts: List[Dict[str, Any]]

# 全局监控服务实例
monitor_service = None

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    global monitor_service
    monitor_service = get_monitor_service()
    
    # 启动监控服务
    await start_monitor_service()
    
    print(f"Polymarket监控系统API已启动: http://{config.WEB_CONFIG['host']}:{config.WEB_CONFIG['port']}")

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    if monitor_service:
        await monitor_service.shutdown()
    print("Polymarket监控系统API已关闭")

# API端点
@app.get("/", response_class=HTMLResponse)
async def root():
    """根端点 - 返回API文档链接"""
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{config.WEB_CONFIG['title']}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                background-color: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #333;
                border-bottom: 2px solid #4CAF50;
                padding-bottom: 10px;
            }}
            .endpoint {{
                background-color: #f9f9f9;
                padding: 15px;
                margin: 10px 0;
                border-left: 4px solid #4CAF50;
                border-radius: 5px;
            }}
            .method {{
                display: inline-block;
                padding: 3px 8px;
                background-color: #4CAF50;
                color: white;
                border-radius: 3px;
                font-weight: bold;
                margin-right: 10px;
            }}
            .url {{
                font-family: monospace;
                color: #2196F3;
            }}
            .description {{
                margin-top: 10px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔍 {config.WEB_CONFIG['title']}</h1>
            <p>实时监控Polymarket预测市场，重点关注科技和政治类市场。</p>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/api/status</span>
                <div class="description">获取系统状态信息</div>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/api/markets/tech</span>
                <div class="description">获取科技类市场数据</div>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/api/markets/politics</span>
                <div class="description">获取政治类市场数据</div>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/api/analysis</span>
                <div class="description">获取市场分析报告</div>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/api/alerts</span>
                <div class="description">获取系统警报</div>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span>
                <span class="url">/docs</span>
                <div class="description">查看完整的API文档 (Swagger UI)</div>
            </div>
            
            <div style="margin-top: 30px; padding: 15px; background-color: #e8f5e9; border-radius: 5px;">
                <strong>📊 监控配置:</strong>
                <ul>
                    <li>更新间隔: {config.UPDATE_INTERVAL} 秒</li>
                    <li>重点关注: 科技类 ({len(config.TECH_KEYWORDS)} 个关键词)</li>
                    <li>重点关注: 政治类 ({len(config.POLITICS_KEYWORDS)} 个关键词)</li>
                    <li>警报阈值: 价格变化 {config.ALERT_THRESHOLDS['price_change_1h']*100}%</li>
                </ul>
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/api/status", response_model=SystemStatusResponse)
async def get_system_status():
    """获取系统状态"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        status = await monitor_service.get_system_status()
        return status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取系统状态失败: {str(e)}")

@app.get("/api/markets/tech", response_model=List[MarketResponse])
async def get_tech_markets(
    limit: int = Query(10, ge=1, le=100, description="返回的市场数量")
):
    """获取科技类市场"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        result = await monitor_service.get_tech_markets(limit)
        markets = result.get("markets", [])
        
        # 转换为响应模型
        response_markets = []
        for market in markets:
            response_markets.append(MarketResponse(
                id=market.get("id", ""),
                question=market.get("question", ""),
                volume=market.get("volume", 0),
                liquidity=market.get("liquidity", 0),
                category=market.get("category", ""),
                is_tech=market.get("is_tech", False),
                is_politics=market.get("is_politics", False),
                popularity_score=market.get("popularity_score", 0),
                outcomes=market.get("outcomes", []),
                last_updated=market.get("last_updated", datetime.now().isoformat()),
            ))
        
        return response_markets
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取科技类市场失败: {str(e)}")

@app.get("/api/markets/politics", response_model=List[MarketResponse])
async def get_politics_markets(
    limit: int = Query(10, ge=1, le=100, description="返回的市场数量")
):
    """获取政治类市场"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        result = await monitor_service.get_politics_markets(limit)
        markets = result.get("markets", [])
        
        # 转换为响应模型
        response_markets = []
        for market in markets:
            response_markets.append(MarketResponse(
                id=market.get("id", ""),
                question=market.get("question", ""),
                volume=market.get("volume", 0),
                liquidity=market.get("liquidity", 0),
                category=market.get("category", ""),
                is_tech=market.get("is_tech", False),
                is_politics=market.get("is_politics", False),
                popularity_score=market.get("popularity_score", 0),
                outcomes=market.get("outcomes", []),
                last_updated=market.get("last_updated", datetime.now().isoformat()),
            ))
        
        return response_markets
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取政治类市场失败: {str(e)}")

@app.get("/api/analysis", response_model=AnalysisResponse)
async def get_market_analysis():
    """获取市场分析报告"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        result = await monitor_service.get_market_analysis()
        analysis = result.get("analysis", {})
        
        return AnalysisResponse(
            total_markets=analysis.get("total_markets", 0),
            total_volume=analysis.get("total_volume", 0),
            tech_count=analysis.get("tech_count", 0),
            politics_count=analysis.get("politics_count", 0),
            top_markets=analysis.get("top_markets", []),
            trending_categories=analysis.get("trending_categories", {}),
            alerts=analysis.get("alerts", []),
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取市场分析失败: {str(e)}")

@app.get("/api/alerts", response_model=List[AlertResponse])
async def get_alerts(
    limit: int = Query(20, ge=1, le=100, description="返回的警报数量"),
    severity: Optional[str] = Query(None, description="按严重性过滤 (high/medium/low)")
):
    """获取系统警报"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        result = await monitor_service.get_alerts(limit, severity)
        alerts = result.get("alerts", [])
        
        # 转换为响应模型
        response_alerts = []
        for alert in alerts:
            response_alerts.append(AlertResponse(
                id=alert.get("id", 0),
                market_id=alert.get("market_id", ""),
                alert_type=alert.get("alert_type", ""),
                severity=alert.get("severity", ""),
                message=alert.get("message", ""),
                data=alert.get("data", {}),
                created_at=alert.get("created_at", datetime.now().isoformat()),
                acknowledged=alert.get("acknowledged", False),
            ))
        
        return response_alerts
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取警报失败: {str(e)}")

@app.post("/api/update")
async def trigger_update(background_tasks: BackgroundTasks):
    """手动触发数据更新"""
    try:
        if not monitor_service:
            raise HTTPException(status_code=503, detail="监控服务未初始化")
        
        # 在后台执行更新
        background_tasks.add_task(monitor_service.update_market_data)
        
        return {"message": "数据更新已触发", "timestamp": datetime.now().isoformat()}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"触发更新失败: {str(e)}")

@app.get("/api/health")
async def health_check():
    """健康检查端点"""
    try:
        status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "service": "polymarket-monitor",
            "version": "1.0.0",
        }
        
        # 检查监控服务状态
        if monitor_service:
            service_status = await monitor_service.get_system_status()
            status.update({
                "monitor_running": service_status.get("is_running", False),
                "market_count": service_status.get("market_count", 0),
                "last_update": service_status.get("last_update_time"),
            })
        
        return status
        
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }
        )

def run_api():
    """运行API服务器"""
    uvicorn.run(
        app,
        host=config.WEB_CONFIG["host"],
        port=config.WEB_CONFIG["port"],
        log_level="info"
    )

if __name__ == "__main__":
    run_api()