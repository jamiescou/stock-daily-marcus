#!/usr/bin/env python3
"""A股数据获取与候选股评分（MVP）

目标: 生成 Marcus 《A股每日动量报告》所需的结构化数据。
数据源: 新浪财经实时接口 https://hq.sinajs.cn/list=...
参考: https://github.com/pbstar/watch-stock

说明:
- 这里只做“推荐日报”所需的最小分析，不做回测/下单。
- 扫全市场会很重；默认先“分批扫描 + 缓存股票池 + 只取成交额TopN再评分”。
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

import requests

from stock_universe import load_or_build_universe
from history_features import fetch_hist_feat, feat_to_dict
from stock_search import search_stock_code


@dataclass
class StockQuote:
    code: str
    name: str
    open_price: float
    pre_close: float
    price: float
    high: float
    low: float
    volume_hand: int
    amount_yuan: float
    bid_price: float
    ask_price: float
    bid_volumes: List[int]
    ask_volumes: List[int]
    date: str
    time: str

    @property
    def change(self) -> float:
        if self.pre_close <= 0:
            return 0.0
        return self.price - self.pre_close

    @property
    def change_percent(self) -> float:
        if self.pre_close <= 0:
            return 0.0
        return (self.change / self.pre_close) * 100.0

    @property
    def amplitude_percent(self) -> float:
        if self.pre_close <= 0:
            return 0.0
        return ((self.high - self.low) / self.pre_close) * 100.0

    @property
    def amount_wan(self) -> float:
        return self.amount_yuan / 10000.0


class AStockDataFetcher:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://finance.sina.com.cn",
            }
        )

    def quote_one(self, code_or_name: str) -> Optional[Dict]:
        """查询单只股票实时行情（支持代码或中文名）。"""
        code = search_stock_code(code_or_name)
        if not code:
            return None
        qs = self.fetch_sina_quotes([code])
        if not qs:
            return None
        q = qs[0]
        scored = self.score_quote(q)
        return scored

    def _load_config(self, config_path: str) -> Dict:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _decode_gbk(self, raw: bytes) -> str:
        for enc in ("gbk", "gb18030", "utf-8"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("latin-1", errors="ignore")

    def fetch_sina_quotes(self, codes: List[str]) -> List[StockQuote]:
        if not codes:
            return []

        batch_size = 20
        out: List[StockQuote] = []
        for i in range(0, len(codes), batch_size):
            batch = codes[i : i + batch_size]
            url = f"https://hq.sinajs.cn/list={','.join(batch)}"

            try:
                resp = self.session.get(url, timeout=10)
                resp.raise_for_status()
                text = self._decode_gbk(resp.content)

                for line in text.strip().split("\n"):
                    m = re.match(r"var hq_str_([^=]+)=\"([^\"]*)\"", line)
                    if not m:
                        continue
                    code = m.group(1).lower()
                    if code not in batch:
                        continue
                    q = self._parse_sina_line(code, m.group(2))
                    if q:
                        out.append(q)

            except Exception as e:
                print(f"fetch_sina_quotes failed: {url} err={e}")

            time.sleep(0.25)

        return out

    def _parse_sina_line(self, code: str, data_str: str) -> Optional[StockQuote]:
        parts = data_str.split(",")
        if len(parts) < 32:
            return None

        name = (parts[0] or "").strip()
        if not name:
            return None

        def f(idx: int) -> float:
            try:
                return float(parts[idx]) if parts[idx] else 0.0
            except Exception:
                return 0.0

        def i(idx: int) -> int:
            try:
                return int(float(parts[idx])) if parts[idx] else 0
            except Exception:
                return 0

        open_price = f(1)
        pre_close = f(2)
        price = f(3)
        high = f(4)
        low = f(5)
        bid_price = f(6)
        ask_price = f(7)
        volume_hand = i(8)
        amount_yuan = f(9)
        bid_volumes = [i(x) for x in range(10, 15)]
        ask_volumes = [i(x) for x in range(20, 25)]
        date = (parts[30] or "").strip()
        t = (parts[31] or "").strip()

        if pre_close <= 0 or price <= 0:
            return None

        return StockQuote(
            code=code,
            name=name,
            open_price=open_price,
            pre_close=pre_close,
            price=price,
            high=high,
            low=low,
            volume_hand=volume_hand,
            amount_yuan=amount_yuan,
            bid_price=bid_price,
            ask_price=ask_price,
            bid_volumes=bid_volumes,
            ask_volumes=ask_volumes,
            date=date,
            time=t,
        )

    def get_indices(self) -> Dict:
        idx_codes = self.config.get("indices", {}).get("main", [])
        quotes = self.fetch_sina_quotes(idx_codes)
        out: Dict = {}
        for q in quotes:
            out[q.code] = {
                "name": q.name,
                "price": q.price,
                "change": q.change,
                "change_percent": round(q.change_percent, 2),
                "volume": q.volume_hand,
                "amount": round(q.amount_wan, 2),
            }
        return out

    def _orderbook_imbalance(self, q: StockQuote) -> float:
        bid3 = sum(q.bid_volumes[:3])
        ask3 = sum(q.ask_volumes[:3])
        if ask3 <= 0:
            return 999.0 if bid3 > 0 else 1.0
        return bid3 / ask3

    def score_quote(self, q: StockQuote) -> Dict:
        p = self.config.get("analysis_params", {})
        amount_threshold_wan = float(p.get("amount_threshold_wan", 100000.0))
        amp_th = float(p.get("amplitude_threshold", 5.0))
        imb_th = float(p.get("orderbook_imbalance_threshold", 1.5))

        pct = q.change_percent

        # 历史特征（最小集，用于区分反转/补涨组）
        hist = fetch_hist_feat(q.code)
        hist_dict = feat_to_dict(hist) if hist else {}

        # 因子 1: 动量
        if pct >= 5:
            momentum = 1.0
        elif pct >= 2:
            momentum = 0.7
        elif pct >= 0:
            momentum = 0.4
        elif pct <= -5:
            momentum = -0.8
        elif pct <= -2:
            momentum = -0.5
        else:
            momentum = -0.2

        # 因子 2: 流动性
        if q.amount_wan >= amount_threshold_wan * 3:
            liq = 1.0
        elif q.amount_wan >= amount_threshold_wan:
            liq = 0.6
        elif q.amount_wan >= amount_threshold_wan * 0.5:
            liq = 0.2
        else:
            liq = -0.2

        # 因子 3: 波动
        amp = q.amplitude_percent
        if 3 <= amp <= 8:
            vol = 0.4
        elif amp >= 12:
            vol = -0.3
        elif amp >= amp_th:
            vol = 0.2
        else:
            vol = 0.0

        # 因子 4: 盘口
        imbalance = self._orderbook_imbalance(q)
        if imbalance >= imb_th:
            ob = 0.5
        elif imbalance <= 1 / imb_th:
            ob = -0.5
        else:
            ob = 0.0

        # 综合分（-1..+1）→ 胜率
        combined = 0.45 * momentum + 0.25 * liq + 0.15 * vol + 0.15 * ob
        win_min = float(p.get("win_probability_min", 20))
        win_max = float(p.get("win_probability_max", 85))
        win = win_min + (combined + 1) / 2 * (win_max - win_min)
        win = max(win_min, min(win_max, win))

        if win >= 75 and pct > 0:
            signal = "买入"
        elif win >= 65:
            signal = "关注"
        elif win >= 55:
            signal = "观望"
        else:
            signal = "回避"

        why = self._explain(q, win, imbalance)
        if hist_dict:
            # 把历史维度追加到解释里，确保可读
            why = (
                why
                + f"；20日涨跌{hist_dict.get('ret_20d', 'NA')}%"
                + f"；20日位置{hist_dict.get('pos_20d', 'NA')}"
            )

        return {
            "symbol": q.code,
            "name": q.name,
            "price": q.price,
            "change_percent": round(pct, 2),
            "amount_wan": round(q.amount_wan, 2),
            "amplitude": round(amp, 2),
            "orderbook_imbalance": round(imbalance, 2),
            "win_probability": int(round(win)),
            "signal": signal,
            "analysis": why,
            "history": hist_dict,
            "timestamp": datetime.now().isoformat(),
        }

    def _explain(self, q: StockQuote, win: float, imbalance: float) -> str:
        parts: List[str] = []
        pct = q.change_percent
        if pct >= 5:
            parts.append("涨幅>5%，短线动量强")
        elif pct >= 2:
            parts.append("涨幅2-5%，动量偏强")
        elif pct > 0:
            parts.append("小幅上涨，动量温和")
        elif pct <= -2:
            parts.append("回撤偏大，注意风险")

        th = float(self.config.get("analysis_params", {}).get("amount_threshold_wan", 100000.0))
        if q.amount_wan >= th * 2:
            parts.append("成交额放大，资金关注度高")
        elif q.amount_wan < th * 0.5:
            parts.append("成交额偏低，容量一般")

        if q.amplitude_percent >= 10:
            parts.append("振幅大，波动高")

        imb_th = float(self.config.get("analysis_params", {}).get("orderbook_imbalance_threshold", 1.5))
        if imbalance >= imb_th:
            parts.append("买盘占优")
        elif imbalance <= 1 / imb_th:
            parts.append("卖压偏重")

        if win >= 75:
            parts.append("综合评分强，>5% 概率更高")
        elif win >= 65:
            parts.append("综合评分良好，择机参与")
        else:
            parts.append("综合评分一般，等待确认")

        return "；".join(parts)

    def determine_market_stance(self, indices: Dict) -> str:
        if not indices:
            return "保守买入（Conservative Buy / 小仓位）"

        changes = [float(v.get("change_percent", 0.0)) for v in indices.values()]
        avg = sum(changes) / max(len(changes), 1)

        if avg >= 0.8:
            return "激进买入（Aggressive Buy）"
        if avg >= 0.2:
            return "保守买入（Conservative Buy / 小仓位）"
        return "持币观望（Hold / Cash）"

    def _is_st_stock(self, item: Dict) -> bool:
        name = str(item.get("name", "") or "").upper()
        return "ST" in name

    def _is_limit_up(self, item: Dict) -> bool:
        pct = float(item.get("change_percent", 0) or 0)
        name = str(item.get("name", "") or "").upper()
        limit = 5.0 if "ST" in name else 9.8
        return pct >= limit

    def _is_tradeable_candidate(self, item: Dict) -> bool:
        if self._is_st_stock(item):
            return False
        if self._is_limit_up(item):
            return False

        amount_wan = float(item.get("amount_wan", 0) or 0)
        pct = float(item.get("change_percent", 0) or 0)
        hist = item.get("history", {}) or {}
        pos20 = float(hist.get("pos_20d", 0.5) or 0.5)
        ret20 = float(hist.get("ret_20d", 0) or 0)

        if amount_wan < 800:
            return False
        if pct >= 8.0:
            return False
        if pos20 >= 0.95 and ret20 >= 15:
            return False

        return True

    def pick_candidates(self, universe_codes: List[str], top_n_by_amount: int = 300, sleep_per_batch: float = 0.25) -> List[StockQuote]:
        """全市场扫描：先取成交额TopN，再做精细评分。

        这是“能推荐”的最稳折中：
        - 不需要你提供股票池
        - 避免对全市场做复杂计算
        - 先用成交额过滤，兼顾容量/可交易性
        """
        batch_size = 20
        quotes: List[StockQuote] = []

        for i in range(0, len(universe_codes), batch_size):
            batch = universe_codes[i : i + batch_size]
            url = f"https://hq.sinajs.cn/list={','.join(batch)}"
            try:
                resp = self.session.get(url, timeout=10)
                resp.raise_for_status()
                text = self._decode_gbk(resp.content)
                for line in text.strip().split("\n"):
                    m = re.match(r"var hq_str_([^=]+)=\"([^\"]*)\"", line)
                    if not m:
                        continue
                    code = m.group(1).lower()
                    if code not in batch:
                        continue
                    q = self._parse_sina_line(code, m.group(2))
                    if q:
                        quotes.append(q)
            except Exception:
                pass

            if (i // batch_size) % 20 == 0 and i > 0:
                # 每400只休息一下，减少被限流风险
                time.sleep(1.0)
            else:
                time.sleep(sleep_per_batch)

        # 按成交额排序取TopN
        quotes.sort(key=lambda q: q.amount_wan, reverse=True)
        return quotes[:top_n_by_amount]

    def run(self) -> Dict:
        indices = self.get_indices()

        # 1) 构建/加载全市场股票池（缓存）
        universe = load_or_build_universe("data")
        universe_codes = [x["code"] for x in universe if x.get("code")]
        if not universe_codes:
            # 退化：使用 config.json 的 symbols
            universe_codes = self.config.get("symbols", [])

        # 2) 全市场扫描 -> 成交额TopN
        top_n = int(self.config.get("scan", {}).get("top_n_by_amount", 300)) if isinstance(self.config.get("scan"), dict) else 300
        candidates = self.pick_candidates(universe_codes, top_n_by_amount=top_n)

        # 3) 分两种风格出 Top5
        scored = [self.score_quote(q) for q in candidates]
        tradeable = [x for x in scored if self._is_tradeable_candidate(x)]

        momentum = sorted(
            tradeable,
            key=lambda x: (
                x.get("win_probability", 0),
                x.get("change_percent", 0),
                x.get("amount_wan", 0),
                x.get("history", {}).get("ret_20d", 0),
            ),
            reverse=True,
        )

        # 反转/补涨：
        # - 过去20日偏弱/回撤更大（ret_20d 低、dd_20d 更负）
        # - 但当下不崩（今日涨跌幅接近0或小幅转强）
        def _rev_key(x):
            h = x.get("history", {}) or {}
            ret20 = float(h.get("ret_20d", 0) or 0)
            dd20 = float(h.get("dd_20d", 0) or 0)
            pos20 = float(h.get("pos_20d", 0.5) or 0.5)
            chg = float(x.get("change_percent", 0) or 0)
            # ret20 越低越反转；dd20 越负越反转；pos20 越低越可能补涨
            return (
                x.get("win_probability", 0),
                -ret20,
                -dd20,
                -abs(chg - 0.5),
                -pos20,
            )

        reversal = sorted(tradeable, key=_rev_key, reverse=True)

        # 可选：反转硬过滤，让名单和动量组明显分开
        rf = {}
        scan_cfg = self.config.get("scan")
        if isinstance(scan_cfg, dict):
            rf = scan_cfg.get("reversal_filter") or {}
        if isinstance(rf, dict) and rf.get("enabled"):
            ret20_max = float(rf.get("ret_20d_max", 0.0))
            pos20_max = float(rf.get("pos_20d_max", 0.4))
            dd20_max = float(rf.get("dd_20d_max", -6.0))

            def _pass_rev(x):
                h = x.get("history", {}) or {}
                try:
                    ret20 = float(h.get("ret_20d"))
                    pos20 = float(h.get("pos_20d"))
                    dd20 = float(h.get("dd_20d"))
                except Exception:
                    return False
                # 过去20日不强（<=ret20_max），位置偏低（<=pos20_max），且有一定回撤（<=dd20_max）
                return (ret20 <= ret20_max) and (pos20 <= pos20_max) and (dd20 <= dd20_max)

            reversal = [x for x in reversal if _pass_rev(x)]

        stance = self.determine_market_stance(indices)

        return {
            "timestamp": datetime.now().isoformat(),
            "market": "A股",
            "market_stance": stance,
            "indices": indices,
            "universe_size": len(universe_codes),
            "scan_candidates": len(candidates),
            "lists": {
                "momentum": momentum[:5],
                "reversal": reversal[:5],
            },
            "risk_factors": [
                "已自动剔除 ST/*ST、涨停或接近涨停后难成交标的",
                "已提高流动性要求，但盘中仍需警惕滑点与冲高回落",
                "控制单票仓位，避免在 8% 以上涨幅位置追高",
            ],
        }


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)

    fetcher = AStockDataFetcher("config.json")
    result = fetcher.run()

    os.makedirs("data", exist_ok=True)
    out_path = os.path.join("data", f"analysis_a_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"saved: {out_path}")
    print(result.get("market_stance"))
    print("momentum top5:")
    for i, s in enumerate(result.get("lists", {}).get("momentum", [])[:5], 1):
        print(f"{i}) {s['symbol']} {s['name']} win={s['win_probability']}% chg={s['change_percent']}% amt={s['amount_wan']}万")
    print("reversal top5:")
    for i, s in enumerate(result.get("lists", {}).get("reversal", [])[:5], 1):
        print(f"{i}) {s['symbol']} {s['name']} win={s['win_probability']}% chg={s['change_percent']}% amt={s['amount_wan']}万")


if __name__ == "__main__":
    main()
