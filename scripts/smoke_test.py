import sys
import json
from datetime import datetime as dt

sys.path.append(r"d:\github\uglycow\XTrendTradeBot\src")
from xtrendbot.scanner import Scanner
from xtrendbot.analyzer import Analyzer
from xtrendbot.strategy import Strategy


def main():
    sc = Scanner(r"d:\github\uglycow\XTrendTradeBot\config.yaml")
    apify_tweets = list(sc.from_apify(limit=20))
    sample = [
        {"id": "1", "user_id": "123456", "text": "$BTC 看涨 breakout 强势", "created_at": dt.utcnow().isoformat()},
        {"id": "2", "user_id": "234567", "text": "$BTC buy long 机构入场", "created_at": dt.utcnow().isoformat()},
        {"id": "3", "user_id": "345678", "text": "#BTC bullish breakout", "created_at": dt.utcnow().isoformat()},
    ]
    t = apify_tweets if apify_tweets else list(sc.process_stream(sample))
    an = Analyzer(api_key="", config_path=r"d:\github\uglycow\XTrendTradeBot\config.yaml")
    st = Strategy({}, paper_trading=True)
    print("tweets", len(t))
    for tt in t:
        res = an.analyze(tt.text)
        st.register_event(tt.user_id, res["symbol"], res["sentiment"], res["score"], tt.created_at)
        print("res", json.dumps(res, ensure_ascii=False))
    dec = st.decide("BTC")
    print("decision", dec)


if __name__ == "__main__":
    main()
