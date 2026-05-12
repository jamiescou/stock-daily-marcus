#!/usr/bin/env python3
"""
股票数据获取脚本
支持多个数据源：Alpha Vantage、Yahoo Finance（备用）、本地数据
"""

import os
import json
import requests
import pandas as pd
from datetime import datetime, timedelta
import time
from typing import Dict, List, Optional
import sys

class StockDataFetcher:
    def __init__(self, config_path: str = "config.json"):
        """初始化数据获取器"""
        self.config = self.load_config(config_path)
        self.session = requests.Session()
        
    def load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        default_config = {
            "data_sources": {
                "alpha_vantage": {
                    "api_key": "demo",  # 需要替换为实际 API key
                    "base_url": "https://www.alphavantage.co/query"
                },
                "yfinance": {
                    "enabled": True
                }
            },
            "market": "US",  # US, HK, CN
            "symbols": ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX"],
            "indicators": ["SMA", "RSI", "MACD", "Volume"],
            "update_interval": 300  # 5分钟
        }
        
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                # 合并配置
                default_config.update(user_config)
        
        return default_config
    
    def get_alpha_vantage_data(self, symbol: str, function: str = "TIME_SERIES_DAILY") -> Optional[Dict]:
        """从 Alpha Vantage 获取数据"""
        api_key = self.config["data_sources"]["alpha_vantage"]["api_key"]
        base_url = self.config["data_sources"]["alpha_vantage"]["base_url"]
        
        params = {
            "function": function,
            "symbol": symbol,
            "apikey": api_key,
            "outputsize": "compact"
        }
        
        try:
            response = self.session.get(base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if "Error Message" in data:
                print(f"Alpha Vantage 错误: {data['Error Message']}")
                return None
                
            return data
            
        except Exception as e:
            print(f"获取 {symbol} 数据失败: {e}")
            return None
    
    def get_market_indices(self) -> Dict:
        """获取主要市场指数"""
        indices = {}
        
        # 美股指数
        us_indices = {
            "SPX": "^GSPC",  # S&P 500
            "DJI": "^DJI",   # Dow Jones
            "IXIC": "^IXIC", # NASDAQ
            "VIX": "^VIX"    # VIX 恐慌指数
        }
        
        for name, symbol in us_indices.items():
            data = self.get_alpha_vantage_data(symbol, "GLOBAL_QUOTE")
            if data and "Global Quote" in data:
                indices[name] = data["Global Quote"]
            time.sleep(12)  # Alpha Vantage 免费版限制 5 calls/min
        
        return indices
    
    def get_technical_indicators(self, symbol: str) -> Dict:
        """获取技术指标"""
        indicators = {}
        
        # RSI
        rsi_data = self.get_alpha_vantage_data(symbol, "RSI")
        if rsi_data and "Technical Analysis: RSI" in rsi_data:
            latest = list(rsi_data["Technical Analysis: RSI"].items())[0]
            indicators["RSI"] = float(latest[1]["RSI"])
        
        time.sleep(12)
        
        # MACD
        macd_data = self.get_alpha_vantage_data(symbol, "MACD")
        if macd_data and "Technical Analysis: MACD" in macd_data:
            latest = list(macd_data["Technical Analysis: MACD"].items())[0]
            indicators["MACD"] = latest[1]
        
        time.sleep(12)
        
        # SMA
        sma_data = self.get_alpha_vantage_data(symbol, "SMA")
        if sma_data and "Technical Analysis: SMA" in sma_data:
            latest = list(sma_data["Technical Analysis: SMA"].items())[0]
            indicators["SMA"] = latest[1]
        
        return indicators
    
    def analyze_stock(self, symbol: str) -> Dict:
        """分析单只股票"""
        print(f"分析 {symbol}...")
        
        # 获取日线数据
        daily_data = self.get_alpha_vantage_data(symbol)
        if not daily_data or "Time Series (Daily)" not in daily_data:
            return {"symbol": symbol, "error": "无法获取数据"}
        
        time_series = daily_data["Time Series (Daily)"]
        dates = sorted(time_series.keys(), reverse=True)
        
        if len(dates) < 2:
            return {"symbol": symbol, "error": "数据不足"}
        
        latest = time_series[dates[0]]
        prev = time_series[dates[1]]
        
        # 计算变化
        close = float(latest["4. close"])
        prev_close = float(prev["4. close"])
        change_pct = ((close - prev_close) / prev_close) * 100
        
        # 获取技术指标
        indicators = self.get_technical_indicators(symbol)
        
        # 计算胜率概率（简化版）
        win_probability = self.calculate_win_probability(symbol, close, change_pct, indicators)
        
        return {
            "symbol": symbol,
            "price": close,
            "change_pct": change_pct,
            "volume": int(latest["5. volume"]),
            "indicators": indicators,
            "win_probability": win_probability,
            "analysis": self.generate_analysis(symbol, close, change_pct, indicators)
        }
    
    def calculate_win_probability(self, symbol: str, price: float, change_pct: float, indicators: Dict) -> int:
        """计算胜率概率（0-100%）"""
        score = 50  # 基准分
        
        # RSI 分析
        if "RSI" in indicators:
            rsi = indicators["RSI"]
            if rsi < 30:
                score += 15  # 超卖，反弹概率高
            elif rsi > 70:
                score -= 10  # 超买，回调风险
        
        # 价格变化
        if change_pct > 2:
            score += 10  # 强势上涨
        elif change_pct < -2:
            score -= 5   # 弱势
        
        # 成交量（需要更多数据）
        
        # 确保在 20-85 范围内
        score = max(20, min(85, score))
        
        return int(score)
    
    def generate_analysis(self, symbol: str, price: float, change_pct: float, indicators: Dict) -> str:
        """生成分析理由"""
        reasons = []
        
        if "RSI" in indicators:
            rsi = indicators["RSI"]
            if rsi < 30:
                reasons.append("RSI 显示超卖，技术性反弹概率较高")
            elif rsi > 70:
                reasons.append("RSI 显示超买，注意短期回调风险")
            else:
                reasons.append("RSI 处于中性区间")
        
        if change_pct > 3:
            reasons.append("昨日涨幅超过 3%，显示强势动量")
        elif change_pct < -3:
            reasons.append("昨日跌幅较大，需谨慎观察")
        
        # 根据股票添加特定分析
        tech_stocks = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META"]
        if symbol in tech_stocks:
            reasons.append("科技股板块近期表现活跃")
        
        if symbol == "NVDA":
            reasons.append("AI 芯片龙头，受益于人工智能浪潮")
        elif symbol == "TSLA":
            reasons.append("电动车龙头，波动性较大")
        
        return "；".join(reasons) if reasons else "技术面中性，需结合市场情绪判断"
    
    def run_analysis(self) -> Dict:
        """运行完整分析"""
        print("开始市场分析...")
        
        # 获取市场指数
        print("获取市场指数...")
        indices = self.get_market_indices()
        
        # 分析个股
        print("分析个股...")
        stocks_analysis = []
        
        for symbol in self.config["symbols"][:8]:  # 限制分析数量
            analysis = self.analyze_stock(symbol)
            stocks_analysis.append(analysis)
            time.sleep(13)  # 遵守 API 限制
        
        # 排序并选择前5
        stocks_analysis.sort(key=lambda x: x.get("win_probability", 0), reverse=True)
        top_5 = stocks_analysis[:5]
        
        # 确定市场立场
        market_stance = self.determine_market_stance(indices, stocks_analysis)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "market_stance": market_stance,
            "indices": indices,
            "top_5_stocks": top_5,
            "risk_factors": self.identify_risk_factors(indices, stocks_analysis)
        }
    
    def determine_market_stance(self, indices: Dict, stocks_analysis: List) -> str:
        """确定市场立场"""
        # 简化逻辑，实际需要更复杂的分析
        vix_change = 0
        if "VIX" in indices and "05. price" in indices["VIX"]:
            vix_price = float(indices["VIX"]["05. price"])
            # VIX > 20 表示市场恐慌
            if vix_price > 25:
                return "持币观望（Hold / Cash）"
            elif vix_price > 20:
                return "保守买入（Conservative Buy）"
        
        # 检查个股表现
        positive_count = sum(1 for stock in stocks_analysis if stock.get("change_pct", 0) > 0)
        if positive_count >= len(stocks_analysis) * 0.7:
            return "激进买入（Aggressive Buy）"
        elif positive_count >= len(stocks_analysis) * 0.4:
            return "保守买入（Conservative Buy）"
        else:
            return "持币观望（Hold / Cash）"
    
    def identify_risk_factors(self, indices: Dict, stocks_analysis: List) -> List[str]:
        """识别风险因素"""
        risks = []
        
        # VIX 风险
        if "VIX" in indices and "05. price" in indices["VIX"]:
            vix_price = float(indices["VIX"]["05. price"])
            if vix_price > 25:
                risks.append("VIX 恐慌指数处于高位，市场波动加剧")
            elif vix_price > 20:
                risks.append("VIX 恐慌指数升高，需注意风险")
        
        # 个股风险
        big_drops = [s["symbol"] for s in stocks_analysis if s.get("change_pct", 0) < -5]
        if big_drops:
            risks.append(f"{', '.join(big_drops)} 昨日跌幅超过 5%，需谨慎")
        
        # 通用风险
        risks.append("美联储政策不确定性")
        risks.append("地缘政治风险")
        
        return risks

def main():
    """主函数"""
    fetcher = StockDataFetcher()
    
    print("=" * 50)
    print("Marcus 每日动量报告数据收集")
    print("=" * 50)
    
    # 运行分析
    analysis_result = fetcher.run_analysis()
    
    # 保存结果
    output_file = f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(analysis_result, f, indent=2, ensure_ascii=False)
    
    print(f"\n分析完成！结果已保存到: {output_file}")
    
    # 打印摘要
    print("\n" + "=" * 50)
    print("分析摘要:")
    print(f"市场立场: {analysis_result['market_stance']}")
    print("\nTop 5 观察名单:")
    for i, stock in enumerate(analysis_result['top_5_stocks'], 1):
        print(f"{i}) {stock['symbol']}: {stock.get('win_probability', 'N/A')}% - {stock.get('analysis', '')}")
    
    print("\n主要风险:")
    for risk in analysis_result['risk_factors'][:3]:
        print(f"• {risk}")

if __name__ == "__main__":
    main()