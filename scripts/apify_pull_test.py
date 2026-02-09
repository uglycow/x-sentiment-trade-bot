import sys
import os
import json
from datetime import datetime as dt

sys.path.append(r"d:\github\uglycow\XTrendTradeBot\src")
from xtrendbot.scanner import Scanner


def main():
    cfg = r"d:\github\uglycow\XTrendTradeBot\config.yaml"
    sc = Scanner(cfg)
    items = list(sc.from_apify(limit=50))
    print("apify_items", len(items))
    for t in items[:20]:
        print(
            json.dumps(
                {
                    "id": t.id,
                    "user_id": t.user_id,
                    "text": (t.text[:160] + "...") if len(t.text) > 160 else t.text,
                    "created_at": t.created_at.isoformat(),
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
