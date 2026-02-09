import time
import os
import json
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, List, Dict, Optional, Generator
try:
    import yaml  # type: ignore
except Exception:
    yaml = None
from urllib import request, parse


@dataclass
class Tweet:
    id: str
    user_id: str
    text: str
    created_at: datetime


class Scanner:
    def __init__(self, config_path: str):
        cfg = {}
        try:
            if yaml:
                with open(config_path, "r", encoding="utf-8") as f:
                    cfg = yaml.safe_load(f) or {}
        except Exception:
            cfg = {}
        sc = cfg.get("scanner", {})
        self.rate_limit_window_sec: int = int(sc.get("rate_limit_window_sec", 60))
        self.max_per_window: int = int(sc.get("max_per_window", 200))
        self.cache_path: str = sc.get("cache_path", "cache/apify_cache.json")
        self._requests_window = deque()
        ap = sc.get("apify", {})
        self.apify_token: Optional[str] = ap.get("token") or os.getenv("APIFY_TOKEN")
        self.apify_dataset_id: Optional[str] = ap.get("dataset_id")
        self.apify_actor_id: Optional[str] = ap.get("actor_id")
        self._apify_seen_ids = set()

    def allow_request(self) -> bool:
        now = time.time()
        while self._requests_window and now - self._requests_window[0] > self.rate_limit_window_sec:
            self._requests_window.popleft()
        if len(self._requests_window) < self.max_per_window:
            self._requests_window.append(now)
            return True
        return False

    def next_backoff_seconds(self, attempt: int) -> float:
        return min(60.0, (2 ** attempt)) + 0.1 * attempt

    def process_stream(self, tweets: Iterable[Dict]) -> Generator[Tweet, None, None]:
        for t in tweets:
            user_id = str(t.get("user_id", ""))
            text = str(t.get("text", ""))
            created_at = t.get("created_at")
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at)
                except Exception:
                    created_at = datetime.utcnow()
            if not isinstance(created_at, datetime):
                created_at = datetime.utcnow()
            yield Tweet(id=str(t.get("id", "")), user_id=user_id, text=text, created_at=created_at)

    def _apify_fetch_items(self, limit: int = 100) -> List[Dict]:
        if not self.apify_dataset_id or not self.apify_token:
            return []
        if not self.allow_request():
            return []
        params = {
            "format": "json",
            "clean": "true",
            "limit": str(limit),
            "desc": "true",
            "token": self.apify_token,
        }
        url = f"https://api.apify.com/v2/datasets/{self.apify_dataset_id}/items?{parse.urlencode(params)}"
        try:
            with request.urlopen(url, timeout=15) as resp:
                data = resp.read()
                arr = json.loads(data.decode("utf-8"))
                if isinstance(arr, list):
                    return arr
        except Exception:
            return []
        return []

    def _apify_fetch_items_via_actor(self, limit: int = 100) -> List[Dict]:
        if not self.apify_actor_id or not self.apify_token:
            return []
        if not self.allow_request():
            return []
        try:
            url_last = f"https://api.apify.com/v2/acts/{self.apify_actor_id}/runs/last?{parse.urlencode({'token': self.apify_token})}"
            with request.urlopen(url_last, timeout=10) as resp:
                run = json.loads(resp.read().decode("utf-8"))
            data = run.get("data") or {}
            dsid = data.get("defaultDatasetId")
            if not dsid:
                return []
            params = {
                "format": "json",
                "clean": "true",
                "limit": str(limit),
                "desc": "true",
                "token": self.apify_token,
            }
            url_items = f"https://api.apify.com/v2/datasets/{dsid}/items?{parse.urlencode(params)}"
            with request.urlopen(url_items, timeout=15) as resp:
                items = json.loads(resp.read().decode("utf-8"))
            if isinstance(items, list):
                return items
            return []
        except Exception:
            return []

    def _load_cache(self) -> List[Dict]:
        if not self.cache_path or not os.path.exists(self.cache_path):
            return []
        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def _save_cache(self, items: List[Dict]):
        if not self.cache_path:
            return
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            with open(self.cache_path, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def from_apify(self, limit: int = 100, use_cache: bool = False) -> Generator[Tweet, None, None]:
        items = []
        if use_cache:
            items = self._load_cache()

        if not items:
            if self.apify_actor_id:
                items = self._apify_fetch_items_via_actor(limit=limit)
            elif self.apify_dataset_id:
                items = self._apify_fetch_items(limit=limit)
            
            if items:
                self._save_cache(items)

        for it in items:
            tid = str(
                it.get("id")
                or it.get("tweetId")
                or it.get("tweet_id")
                or it.get("url", "")
            )
            if tid and tid in self._apify_seen_ids:
                continue
            uid = str(
                (it.get("user") or {}).get("id")
                or it.get("userId")
                or (it.get("author") or {}).get("id")
                or ""
            )
            handle = str(
                (it.get("user") or {}).get("username")
                or it.get("screenName")
                or (it.get("author") or {}).get("username")
                or ""
            )
            text = str(it.get("text") or it.get("fullText") or "")
            ts = it.get("createdAt") or it.get("created_at") or it.get("timestamp")
            created_at = datetime.utcnow()
            if isinstance(ts, str):
                try:
                    created_at = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    created_at = datetime.utcnow()
            self._apify_seen_ids.add(tid)
            yield Tweet(id=tid or "", user_id=uid or handle or "", text=text, created_at=created_at)
