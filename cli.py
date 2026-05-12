#!/usr/bin/env python3
"""stock-daily-marcus CLI

用于把能力暴露成稳定命令接口，方便 OpenClaw 的聊天路由层调用。

用法:
- 查价: python3 cli.py quote <代码或中文名>
- 报告: python3 cli.py report
- 运行: python3 cli.py run
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime

from data_fetcher_a_stock import AStockDataFetcher
from report_generator import ReportGenerator


def _here_cd():
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)


def cmd_quote(args) -> int:
    _here_cd()
    f = AStockDataFetcher("config.json")
    q = f.quote_one(args.query)
    if not q:
        print("未找到股票代码/名称，或实时行情获取失败")
        return 2

    # 直接打印一段适合聊天展示的文本
    hist = q.get("history") or {}
    print("=== 实时行情 ===")
    print(f"标的: {q.get('symbol')} {q.get('name','')}")
    print(f"现价: ¥{float(q.get('price',0)):.2f}  涨跌幅: {float(q.get('change_percent',0)):+.2f}%")
    print(f"成交额: {float(q.get('amount_wan',0)):.0f}万  振幅: {float(q.get('amplitude',0)):.2f}%  盘口强弱(买/卖): {q.get('orderbook_imbalance')}")
    if hist:
        print(f"历史: 5日{hist.get('ret_5d')}%  20日{hist.get('ret_20d')}%  20日回撤{hist.get('dd_20d')}%  20日位置{hist.get('pos_20d')}")
    print(f"胜率概率: {q.get('win_probability')}%  信号: {q.get('signal')}")
    print(f"理由: {q.get('analysis','')}")
    return 0


def cmd_run(args) -> int:
    _here_cd()
    f = AStockDataFetcher("config.json")
    result = f.run()
    os.makedirs("data", exist_ok=True)
    out_path = os.path.join("data", f"analysis_a_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(result, fp, ensure_ascii=False, indent=2)
    print(out_path)
    return 0


def cmd_report(args) -> int:
    _here_cd()

    # 优先使用最新分析文件；没有就现跑
    latest = None
    if os.path.isdir("data"):
        files = [f for f in os.listdir("data") if f.startswith("analysis_a_") and f.endswith(".json")]
        if files:
            files.sort(reverse=True)
            latest = os.path.join("data", files[0])

    if not latest or args.refresh:
        f = AStockDataFetcher("config.json")
        result = f.run()
        os.makedirs("data", exist_ok=True)
        latest = os.path.join("data", f"analysis_a_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(latest, "w", encoding="utf-8") as fp:
            json.dump(result, fp, ensure_ascii=False, indent=2)

    g = ReportGenerator(latest)
    report = g.generate_report()

    if args.save:
        g.save_report(report, "reports")

    # stdout 输出给聊天路由层直接发送
    print(report)
    return 0


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("quote")
    q.add_argument("query")
    q.set_defaults(fn=cmd_quote)

    r = sub.add_parser("report")
    r.add_argument("--refresh", action="store_true", help="强制刷新数据")
    r.add_argument("--save", action="store_true", help="保存到 reports/")
    r.set_defaults(fn=cmd_report)

    run = sub.add_parser("run")
    run.set_defaults(fn=cmd_run)

    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
