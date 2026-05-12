#!/usr/bin/env python3
"""股票搜索（代码/中文名 -> 标准代码）

参考 watch-stock: https://suggest3.sinajs.cn/suggest/type=...&key=...
"""

from __future__ import annotations

import re
from typing import Optional

import requests


SINA_SUGGEST = "https://suggest3.sinajs.cn/suggest/type=11,12,13,14,15,21,22,23,24,25,31,32,33,34,35&key={key}"


def _decode_gbk(raw: bytes) -> str:
    for enc in ("gbk", "gb18030", "utf-8"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("latin-1", errors="ignore")


def normalize_code(s: str) -> Optional[str]:
    s = (s or "").strip().lower()
    if re.match(r"^(sh|sz|bj)\d{6}$", s):
        return s
    if re.match(r"^\d{6}$", s):
        # 默认：6开头上交所，其余深交所
        return ("sh" if s.startswith("6") else "sz") + s
    return None


def search_stock_code(keyword: str) -> Optional[str]:
    kw = (keyword or "").strip()
    if not kw:
        return None

    # 直接是代码
    direct = normalize_code(kw)
    if direct:
        return direct

    url = SINA_SUGGEST.format(key=requests.utils.quote(kw))
    try:
        resp = requests.get(
            url,
            headers={
                "Referer": "https://finance.sina.com.cn",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            },
            timeout=8,
        )
        resp.raise_for_status()
        text = _decode_gbk(resp.content)
        m = re.search(r'var suggestvalue="([^"]+)"', text)
        if not m:
            return None
        items = [x for x in m.group(1).split(";") if x.strip()]
        for item in items:
            parts = item.split(",")
            if len(parts) < 4:
                continue
            full_code = (parts[3] or "").strip().lower()
            if re.match(r"^(sh|sz|bj)\d{6}$", full_code):
                return full_code
    except Exception:
        return None

    return None
