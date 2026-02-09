import json
import os
import re
from typing import Dict, Optional

from dataclasses import dataclass


@dataclass
class AnalysisResult:
    symbol: str
    sentiment: str
    score: float
    reasoning: str


class Analyzer:
    def __init__(self, model_name: str = "gemini-1.5-flash", api_key: Optional[str] = None, config_path: Optional[str] = None):
        self.model_name = model_name
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        self.prompt_text = (
            "You are an assistant that analyzes financial sentiment. "
            "Extract a single symbol (stock or crypto) referenced, determine sentiment "
            "as 'bullish' or 'bearish' or 'neutral', provide a confidence score between 0 and 1, "
            "and a short reasoning. Respond only with JSON of the shape: "
            "{\"symbol\": \"\", \"sentiment\": \"\", \"score\": 0.0, \"reasoning\": \"\"}"
        )
        self._client = None
        self._load_prompt_from_config(config_path)
        self._try_init_client()

    def _load_prompt_from_config(self, config_path: Optional[str]):
        try:
            import yaml  # type: ignore
        except Exception:
            yaml = None
        if not yaml or not config_path:
            return
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
            az = (cfg.get("analyzer") or {})
            m = az.get("model")
            if isinstance(m, str) and m.strip():
                self.model_name = m.strip()
            ptxt = az.get("prompt")
            pfile = az.get("prompt_file")
            if isinstance(ptxt, str) and ptxt.strip():
                self.prompt_text = ptxt
            elif isinstance(pfile, str) and pfile.strip():
                pf = pfile.strip()
                if not os.path.isabs(pf) and config_path:
                    base = os.path.dirname(config_path)
                    pf = os.path.abspath(os.path.join(base, pf))
                with open(pf, "r", encoding="utf-8") as fp:
                    self.prompt_text = fp.read()
        except Exception:
            pass

    def _try_init_client(self):
        if not self.api_key:
            return
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._client = genai.GenerativeModel(self.model_name)
        except Exception:
            self._client = None

    def _normalize(self, data: Dict) -> AnalysisResult:
        symbol = str(data.get("symbol", "")).upper()
        sentiment = str(data.get("sentiment", "neutral")).lower()
        if sentiment not in {"bullish", "bearish", "neutral"}:
            sentiment = "neutral"
        try:
            score = float(data.get("score", 0.0))
        except Exception:
            score = 0.0
        score = max(0.0, min(1.0, score))
        reasoning = str(data.get("reasoning", "")).strip()
        if not symbol:
            symbol = "UNKNOWN"
        return AnalysisResult(symbol=symbol, sentiment=sentiment, score=score, reasoning=reasoning)

    def _local_analyze(self, text: str) -> AnalysisResult:
        symbols = set()
        for m in re.finditer(r"\$([A-Z]{2,10})", text.upper()):
            symbols.add(m.group(1))
        for m in re.finditer(r"#([A-Z]{2,10})", text.upper()):
            symbols.add(m.group(1))
        sentiment = "neutral"
        pos_words = [
            "bullish",
            "看涨",
            "buy",
            "long",
            "上涨",
            "利好",
            "breakout",
            "强势",
        ]
        neg_words = [
            "bearish",
            "看跌",
            "sell",
            "short",
            "下跌",
            "利空",
            "崩",
            "疲软",
        ]
        pu = text.lower()
        pos_hits = sum(1 for w in pos_words if w in pu)
        neg_hits = sum(1 for w in neg_words if w in pu)
        if pos_hits > neg_hits and pos_hits > 0:
            sentiment = "bullish"
        elif neg_hits > pos_hits and neg_hits > 0:
            sentiment = "bearish"
        score = 0.0
        if sentiment != "neutral":
            score = min(1.0, 0.5 + 0.1 * abs(pos_hits - neg_hits))
        symbol = next(iter(symbols), "UNKNOWN")
        reasoning = "local"
        return AnalysisResult(symbol=symbol, sentiment=sentiment, score=score, reasoning=reasoning)

    def analyze(self, text: str) -> Dict:
        if self._client:
            try:
                prompt = f"{self.prompt_text}\nText:\n{text}"
                r = self._client.generate_content(prompt)
                content = r.text if hasattr(r, "text") else str(r)
                try:
                    parsed = json.loads(content)
                except Exception:
                    m = re.search(r"\{[\s\S]*\}", content)
                    parsed = json.loads(m.group(0)) if m else {}
                result = self._normalize(parsed)
                print("analysis_mode", "gemini")
                return {
                    "symbol": result.symbol,
                    "sentiment": result.sentiment,
                    "score": result.score,
                    "reasoning": result.reasoning,
                }
            except Exception:
                pass
        result = self._local_analyze(text)
        print("analysis_mode", "local")
        return {
            "symbol": result.symbol,
            "sentiment": result.sentiment,
            "score": result.score,
            "reasoning": result.reasoning,
        }
