#!/usr/bin/env python3
"""最小历史数据特征（用于日报推荐，不做回测）

目标:
- 给“反转/补涨”分组提供历史维度，避免与动量组高度重合。

实现:
- 使用 akshare 拉取日线复权数据（默认前复权 qfq），取最近 N 日。
- 计算特征：20日涨跌、20日最大回撤、相对位置(当前/20日高低)、5日涨跌。

注意:
- 这是研究/推荐用的数据层最小子集，不涉及交易执行。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class HistFeat:
    code: str
    ret_5d: float
    ret_20d: float
    dd_20d: float
    pos_20d: float


def _to_ak_symbol(code: str) -> Optional[str]:
    code = (code or "").lower().strip()
    if len(code) != 8:
        return None
    if code.startswith("sh") or code.startswith("sz"):
        return code[2:]
    return None


def fetch_hist_feat(code: str, n: int = 30) -> Optional[HistFeat]:
    try:
        import akshare as ak  # type: ignore
        import pandas as pd  # type: ignore

        sym = _to_ak_symbol(code)
        if not sym:
            return None

        df = ak.stock_zh_a_hist(symbol=sym, period="daily", adjust="qfq")
        if df is None or df.empty:
            return None

        # 兼容列名
        close_col = "收盘" if "收盘" in df.columns else ("close" if "close" in df.columns else None)
        if not close_col:
            return None

        closes = df[close_col].astype(float).tolist()
        if len(closes) < 22:
            return None

        cur = closes[-1]
        c_5 = closes[-6]
        c_20 = closes[-21]
        ret_5d = (cur / c_5 - 1) * 100.0
        ret_20d = (cur / c_20 - 1) * 100.0

        window = closes[-21:]
        hi = max(window)
        lo = min(window)
        pos_20d = (cur - lo) / (hi - lo) if hi != lo else 0.5

        # 最大回撤（简单近似：窗口内从峰值到谷值）
        peak = window[0]
        max_dd = 0.0
        for x in window[1:]:
            if x > peak:
                peak = x
            dd = (x / peak - 1) * 100.0
            if dd < max_dd:
                max_dd = dd

        return HistFeat(code=code, ret_5d=ret_5d, ret_20d=ret_20d, dd_20d=max_dd, pos_20d=pos_20d)

    except Exception:
        return None


def feat_to_dict(f: HistFeat) -> Dict:
    return {
        "ret_5d": round(f.ret_5d, 2),
        "ret_20d": round(f.ret_20d, 2),
        "dd_20d": round(f.dd_20d, 2),
        "pos_20d": round(f.pos_20d, 3),
    }
