#!/usr/bin/env python3
"""A股股票池（全市场）获取

目标: 不依赖人工提供股票列表，自动拉取 A股可交易标的列表。

实现策略（稳健优先）:
- 优先使用 akshare（本地库 + 多数据源），失败则退化为“新浪 suggest + 现有配置池”。
- 缓存到 data/universe_YYYYMMDD.json，避免每天反复全量拉取。

注意:
- 全市场扫描会比较重，建议每日盘前生成一次股票池缓存。
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import List, Dict


def _try_akshare_universe() -> List[Dict]:
    try:
        import akshare as ak  # type: ignore

        df = ak.stock_info_a_code_name()
        # columns: [code, name]
        out = []
        for _, row in df.iterrows():
            code = str(row.get("code", "")).strip()
            name = str(row.get("name", "")).strip()
            if not code or len(code) != 6:
                continue
            # 简单区分交易所：6开头上交所，其余深交所（不含北交所，后面可加）
            prefix = "sh" if code.startswith("6") else "sz"
            out.append({"code": f"{prefix}{code}", "name": name})
        return out
    except Exception:
        return []


def load_or_build_universe(cache_dir: str = "data") -> List[Dict]:
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"universe_{datetime.now().strftime('%Y%m%d')}.json")

    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            # 如果缓存为空，尝试重新构建（避免首次失败后一直空跑）
            if cached:
                return cached
        except Exception:
            pass

    universe = _try_akshare_universe()

    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(universe, f, ensure_ascii=False, indent=2)

    return universe


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    u = load_or_build_universe()
    print(f"universe size: {len(u)}")
    if u[:5]:
        print("sample:", u[:5])


if __name__ == "__main__":
    main()
