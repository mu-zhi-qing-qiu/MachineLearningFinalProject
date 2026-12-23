import requests
import pandas as pd
import json
import time
import os

# 15 只同类型股票：Magnificent Seven七巨头 + 8家大型科技/半导体巨头, 共15家
symbols = [
    "aapl", "msft", "googl", "amzn", "meta", "nvda", "tsla",   # 七巨头
    "avgo", "tsm", "mu", "amd", "orcl", "crm", "nflx", "pltr"  # 8家大型科技/半导体巨头
]

headers = {"User-Agent": "Mozilla/5.0"}
base_url = "https://stock.finance.sina.com.cn/usstock/api/jsonp.php/var%20data=/US_MinKService.getDailyK?symbol={symbol}&scale=240&datalen=5000"

os.makedirs("us_stocks", exist_ok=True)

all_frames = []

for sym in symbols:
    url = base_url.format(symbol=sym)
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        text = resp.text
        start = text.index("(") + 1
        end = text.rindex(")")
        data = json.loads(text[start:end])

        if not data:
            print(f"[{sym.upper()}] 返回为空，跳过")
            continue

        df = pd.DataFrame(data)
        df = df.rename(columns={
            "d": "Date", "o": "Open", "h": "High",
            "l": "Low", "c": "Close", "v": "Volume"
        })
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date").reset_index(drop=True)

        # 只保留建模常用列，去掉接口里的 "a" 字段
        keep_cols = ["Date", "Open", "High", "Low", "Close", "Volume"]
        df = df[[c for c in keep_cols if c in df.columns]]

        out_path = f"us_stocks/{sym.upper()}.txt"
        df.to_csv(out_path, sep="\t", index=False)

        # 加一列股票代码，便于合并后区分
        df_tagged = df.copy()
        df_tagged.insert(0, "Symbol", sym.upper())
        all_frames.append(df_tagged)

        print(f"[{sym.upper()}] 下载 {len(df)} 条, "
              f"{df['Date'].min().date()} ~ {df['Date'].max().date()} -> {out_path}")

    except Exception as e:
        print(f"[{sym.upper()}] 下载失败: {e}")

    # 避免请求过快被限流
    time.sleep(1)

# 合并所有股票到一个文件，方便建模
if all_frames:
    merged = pd.concat(all_frames, ignore_index=True)
    merged.to_csv("all_stocks.txt", sep="\t", index=False)
    print(f"\n合并完成: all_stocks.txt, 共 {len(merged)} 行, "
          f"{merged['Symbol'].nunique()} 只股票")
else:
    print("\n没有成功下载任何股票")
