#!/usr/bin/env python3
"""
Marcus 每日动量报告生成器
"""

import json
import os
from datetime import datetime
from typing import Dict, List
import sys

class ReportGenerator:
    def __init__(self, analysis_file: str = None):
        """初始化报告生成器"""
        self.analysis_data = self.load_analysis(analysis_file)
        self.template = self.load_template()
    
    def load_analysis(self, analysis_file: str) -> Dict:
        """加载分析数据"""
        if analysis_file and os.path.exists(analysis_file):
            with open(analysis_file, 'r') as f:
                return json.load(f)
        
        # 如果没有提供文件，使用示例数据
        return self.get_sample_data()
    
    def get_sample_data(self) -> Dict:
        """获取A股示例数据（用于测试）"""
        return {
            "timestamp": datetime.now().isoformat(),
            "market": "A股",
            "market_stance": "保守买入（Conservative Buy）",
            "indices": {
                "sh000001": {
                    "name": "上证指数",
                    "price": 3250.25,
                    "change": 12.50,
                    "change_percent": 0.39,
                    "volume": 450000000,
                    "amount": 3500.25
                },
                "sz399001": {
                    "name": "深证成指",
                    "price": 11850.75,
                    "change": 45.25,
                    "change_percent": 0.38,
                    "volume": 550000000,
                    "amount": 4200.50
                },
                "sz399006": {
                    "name": "创业板指",
                    "price": 2550.80,
                    "change": 18.75,
                    "change_percent": 0.74,
                    "volume": 280000000,
                    "amount": 1800.75
                }
            },
            "top_5_stocks": [
                {
                    "symbol": "sh600519",
                    "name": "贵州茅台",
                    "price": 1925.50,
                    "change_percent": 1.85,
                    "win_probability": 82,
                    "analysis": "白酒龙头，品牌护城河深厚；成交额放大，资金关注度高",
                    "signal": "买入",
                    "market": "上海证券交易所"
                },
                {
                    "symbol": "sz300750",
                    "name": "宁德时代",
                    "price": 285.25,
                    "change_percent": 3.25,
                    "win_probability": 78,
                    "analysis": "新能源电池龙头，受益于电动车趋势；技术面突破关键阻力",
                    "signal": "买入",
                    "market": "深圳证券交易所"
                },
                {
                    "symbol": "sh601318",
                    "name": "中国平安",
                    "price": 52.80,
                    "change_percent": 0.95,
                    "win_probability": 72,
                    "analysis": "保险龙头，金融板块重要标的；估值处于历史低位",
                    "signal": "关注",
                    "market": "上海证券交易所"
                },
                {
                    "symbol": "sz000858",
                    "name": "五粮液",
                    "price": 185.25,
                    "change_percent": 1.35,
                    "win_probability": 68,
                    "analysis": "高端白酒代表，消费复苏受益股；成交活跃，资金流入",
                    "signal": "关注",
                    "market": "深圳证券交易所"
                },
                {
                    "symbol": "sh600036",
                    "name": "招商银行",
                    "price": 38.50,
                    "change_percent": 0.65,
                    "win_probability": 65,
                    "analysis": "零售银行龙头，资产质量优良；股息率具备吸引力",
                    "signal": "观望",
                    "market": "上海证券交易所"
                }
            ],
            "risk_factors": [
                "政策监管不确定性",
                "宏观经济数据波动",
                "外资流动影响",
                "板块轮动加速",
                "月末资金面可能紧张"
            ]
        }
    
    def load_template(self) -> str:
        """加载A股报告模板"""
        return """=== A股每日动量报告 ===
📅 日期: {date}
⏰ 时间: {time}
📊 市场: {market}

🎯 Marcus 的市场立场: {market_stance}
📝 理由: {market_reason}

📈 市场概览:
{market_overview}

🏆 5% 观察名单 (胜率排名前5):
{stock_list}

⚠️ 风险提示:
{risk_list}

💼 A股交易建议:
{trading_advice}

📊 今日关键数据:
{key_metrics}

--- Marcus 签名 ---
"Trade with conviction, manage with discipline. A股市场，机会与风险并存。"
"""
    
    def generate_market_overview(self, indices: Dict) -> str:
        """生成市场概览"""
        lines = []
        
        # A股指数结构: { code: {name, price, change, change_percent, ...} }
        for key, data in indices.items():
            name = data.get("name", key)
            price = data.get("price")
            change = data.get("change")
            change_pct = data.get("change_percent")

            if price is None:
                continue

            try:
                price_num = float(price)
                change_num = float(change) if change is not None else 0.0
                cp_num = float(change_pct) if change_pct is not None else 0.0
                if change_num >= 0:
                    lines.append(f"• {name}: {price_num:.2f} (+{change_num:.2f}, +{cp_num:.2f}%)")
                else:
                    lines.append(f"• {name}: {price_num:.2f} ({change_num:.2f}, {cp_num:.2f}%)")
            except Exception:
                lines.append(f"• {name}: {price} ({change_pct}%)")

        return "\n".join(lines) if lines else "• 市场数据暂不可用"
    
    def generate_stock_list(self, stocks: List[Dict]) -> str:
        """生成股票列表"""
        lines = []

        for i, stock in enumerate(stocks, 1):
            symbol = stock.get("symbol", "N/A")
            name = stock.get("name")
            win_prob = stock.get("win_probability", 0)
            analysis = stock.get("analysis", "")
            price = float(stock.get("price", 0) or 0)
            change_pct = float(stock.get("change_percent", stock.get("change_pct", 0)) or 0)

            # 表情符号表示信心水平
            if win_prob >= 75:
                emoji = "🔥"
            elif win_prob >= 60:
                emoji = "📈"
            else:
                emoji = "⚠️"

            title = f"{symbol}" + (f" ({name})" if name else "")
            lines.append(f"{i}) {emoji} 股票代码: {title}")
            lines.append(f"   • 当前价格: ¥{price:.2f}")
            lines.append(f"   • 涨跌幅: {change_pct:+.2f}%")
            lines.append(f"   • 胜率概率: {win_prob}%")
            lines.append(f"   • 选择理由: {analysis}")
            lines.append("")

        return "\n".join(lines)

    def generate_two_style_lists(self, momentum: List[Dict], reversal: List[Dict]) -> str:
        """生成两种偏好分组的观察名单"""
        blocks = []

        blocks.append("【A】追强势动量（Momentum）")
        blocks.append(self.generate_stock_list(momentum[:5]).rstrip())
        blocks.append("")

        blocks.append("【B】低位反转/补涨（Reversal / Catch-up）")
        blocks.append(self.generate_stock_list(reversal[:5]).rstrip())

        return "\n".join(blocks)
    
    def generate_risk_list(self, risks: List[str]) -> str:
        """生成风险列表"""
        lines = []
        for risk in risks:
            lines.append(f"• {risk}")
        return "\n".join(lines)
    
    def generate_trading_advice(self, market_stance: str) -> str:
        """生成交易建议"""
        advice_map = {
            "激进买入（Aggressive Buy）": """
• 仓位: 可配置 50-70% 资金（避免A股追涨失控）
• 策略: 聚焦强势主线，优先放量突破/趋势延续
• 止损: 3-5%（日内纪律优先）
• 目标: 2-4% 区间内分批止盈
• 注意: 遇到高开过度、涨停板质量差，宁可错过""",
            
            "保守买入（Conservative Buy / 小仓位）": """
• 仓位: 建议 20-40% 资金
• 策略: 只做形态最干净的 1-2 个机会，其余观望
• 止损: 2-4%
• 目标: 1-2.5% 分批止盈
• 注意: 不追高，等回踩/换手确认""",
            
            "持币观望（Hold / Cash）": """
• 仓位: 保持 80% 以上现金
• 策略: 只观察，不开新仓（或仅小仓试错）
• 止损: 严格 1.5-3%
• 目标: 以保本为主，等待市场转强
• 注意: 波动放大时，纪律比观点更重要"""
        }
        
        return advice_map.get(market_stance, """
• 仓位: 根据个人风险承受能力调整
• 策略: 分散与控制回撤优先
• 止损: 必须设置止损
• 目标: 合理预期收益
• 注意: 投资有风险，决策需谨慎""")

    def generate_key_metrics(self, indices: Dict, stocks: List[Dict]) -> str:
        """生成关键指标摘要（用于日报底部，便于快速扫一眼）"""
        lines = []

        # 指数均值涨跌
        idx_changes = []
        for v in indices.values():
            cp = v.get("change_percent")
            if isinstance(cp, (int, float)):
                idx_changes.append(cp)
        if idx_changes:
            avg = sum(idx_changes) / len(idx_changes)
            lines.append(f"• 指数均值涨跌: {avg:+.2f}%")

        # 候选股Top5平均胜率/涨跌（若是分组结构则分别统计）
        def _avg(nums):
            return (sum(nums) / len(nums)) if nums else None

        def _extract_wins(items):
            out = []
            for s in items[:5]:
                wp = s.get("win_probability")
                if isinstance(wp, (int, float)):
                    out.append(float(wp))
            return out

        def _extract_chg(items):
            out = []
            for s in items[:5]:
                cp = s.get("change_percent") or s.get("change_pct")
                if isinstance(cp, (int, float)):
                    out.append(float(cp))
            return out

        if stocks:
            wins = _extract_wins(stocks)
            chgs = _extract_chg(stocks)
            if wins:
                lines.append(f"• Top5 平均胜率: {_avg(wins):.1f}%")
            if chgs:
                lines.append(f"• Top5 平均涨跌: {_avg(chgs):+.2f}%")
        else:
            # 新版 lists 结构时
            mom = (self.analysis_data.get("lists") or {}).get("momentum") or []
            rev = (self.analysis_data.get("lists") or {}).get("reversal") or []
            mw = _avg(_extract_wins(mom))
            rw = _avg(_extract_wins(rev))
            mc = _avg(_extract_chg(mom))
            rc = _avg(_extract_chg(rev))
            if mw is not None:
                lines.append(f"• 动量Top5 平均胜率: {mw:.1f}%")
            if mc is not None:
                lines.append(f"• 动量Top5 平均涨跌: {mc:+.2f}%")
            if rw is not None:
                lines.append(f"• 反转Top5 平均胜率: {rw:.1f}%")
            if rc is not None:
                lines.append(f"• 反转Top5 平均涨跌: {rc:+.2f}%")

        return "\n".join(lines) if lines else "• 暂无关键指标"
    
    def get_market_reason(self, market_stance: str, indices: Dict) -> str:
        """获取市场立场理由"""
        vix_level = 0
        if "VIX" in indices and "05. price" in indices["VIX"]:
            try:
                vix_level = float(indices["VIX"]["05. price"])
            except:
                pass
        
        # A股口径：使用三大指数涨跌幅粗判 + 给出交易员式一句话
        idx_changes = []
        for v in indices.values():
            cp = v.get("change_percent")
            if isinstance(cp, (int, float)):
                idx_changes.append(float(cp))
        avg = sum(idx_changes) / len(idx_changes) if idx_changes else 0.0

        if market_stance.startswith("激进买入"):
            if avg >= 1.0:
                return "三大指数同步走强，情绪偏多；只做最强主线，允许进攻但要有纪律"
            return "指数偏强但分化，进攻可以做，但仓位别满；优先放量突破与趋势延续"

        if market_stance.startswith("保守买入"):
            if abs(avg) <= 0.3:
                return "指数横盘震荡，市场在等方向；小仓位只做形态最干净的机会"
            return "指数小幅偏强/偏弱，信号不够干净；精选个股，严格止损"

        # 持币观望
        if avg <= -1.0:
            return "指数走弱且波动放大，先保命；不猜底，等情绪修复再出手"
        return "市场不确定性偏高，持币观望；只观察不出手（或极小仓试错）"
    
    def generate_report(self) -> str:
        """生成完整报告"""
        now = datetime.now()
        
        # 准备数据
        market_stance = self.analysis_data.get("market_stance", "保守买入（Conservative Buy）")
        indices = self.analysis_data.get("indices", {})
        # 兼容两种结构：旧版 top_5_stocks / 新版 lists{momentum,reversal}
        stocks = self.analysis_data.get("top_5_stocks", [])
        lists = self.analysis_data.get("lists") or {}
        momentum_list = lists.get("momentum") or []
        reversal_list = lists.get("reversal") or []
        risks = self.analysis_data.get("risk_factors", [])
        
        # 生成各部分内容
        market_overview = self.generate_market_overview(indices)

        if momentum_list or reversal_list:
            stock_list = self.generate_two_style_lists(momentum_list, reversal_list)
        else:
            stock_list = self.generate_stock_list(stocks)

        risk_list = self.generate_risk_list(risks)
        trading_advice = self.generate_trading_advice(market_stance)
        market_reason = self.get_market_reason(market_stance, indices)
        
        # 填充模板
        market = self.analysis_data.get("market", "A股")
        key_metrics = self.generate_key_metrics(indices, stocks)

        report = self.template.format(
            date=now.strftime("%Y-%m-%d"),
            time=now.strftime("%H:%M"),
            market=market,
            market_stance=market_stance,
            market_reason=market_reason,
            market_overview=market_overview,
            stock_list=stock_list,
            risk_list=risk_list,
            trading_advice=trading_advice,
            key_metrics=key_metrics
        )
        
        return report
    
    def save_report(self, report: str, output_dir: str = "reports"):
        """保存报告到文件"""
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"marcus_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"报告已保存到: {filepath}")
        return filepath
    
    def print_report(self, report: str):
        """打印报告到控制台"""
        print("\n" + "="*60)
        print("Marcus 每日动量报告")
        print("="*60)
        print(report)
        print("="*60)

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='生成 Marcus 每日动量报告')
    parser.add_argument('--input', '-i', help='分析数据 JSON 文件')
    parser.add_argument('--output', '-o', help='输出目录', default='reports')
    parser.add_argument('--print', '-p', action='store_true', help='打印到控制台')
    
    args = parser.parse_args()
    
    # 生成报告
    generator = ReportGenerator(args.input)
    report = generator.generate_report()
    
    # 保存报告
    saved_file = generator.save_report(report, args.output)
    
    # 打印报告（如果指定）
    if args.print:
        generator.print_report(report)
    
    print(f"\n报告生成完成！文件: {saved_file}")
    
    # 返回报告内容（供其他脚本使用）
    return report

if __name__ == "__main__":
    main()