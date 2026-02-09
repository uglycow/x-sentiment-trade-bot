import sys
import json
import argparse
from datetime import datetime as dt

sys.path.append(r"d:\github\uglycow\XTrendTradeBot\src")
from xtrendbot.scanner import Scanner
from xtrendbot.analyzer import Analyzer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--use-cache", action="store_true", help="Use cached Apify data")
    args = parser.parse_args()

    cfg = r"d:\github\uglycow\XTrendTradeBot\config.yaml"
    sc = Scanner(cfg)
    tweets = list(sc.from_apify(limit=100, use_cache=args.use_cache))
    print("apify_items", len(tweets))
    an = Analyzer(api_key=None, config_path=cfg)
    used_gemini = bool(getattr(an, "_client", None))
    print("gemini_client_initialized", used_gemini)
    for t in tweets[:10]:
        res = an.analyze(t.text)
        print("analysis", json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
