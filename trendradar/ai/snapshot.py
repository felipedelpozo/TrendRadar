"""Read an operator-provided AI summary for display in HTML reports."""

import json
from datetime import datetime
from pathlib import Path

from .analyzer import AIAnalysisResult


_SECTIONS = (
    "core_trends",
    "sentiment_controversy",
    "signals",
    "rss_insights",
    "search_insights",
    "outlook_strategy",
)
_MAX_BYTES = 64 * 1024


def load_ai_snapshot(path: str | Path) -> AIAnalysisResult | None:
    """Load a flat JSON object with an ISO timestamp, RSS count and plain-text sections.

    The ``generated_at`` value must include a UTC offset, ``rss_analyzed`` must
    be positive, and at least one supported analysis section must contain text.
    A missing or malformed snapshot must never interrupt regular RSS reports.
    """
    try:
        with Path(path).open("rb") as file:
            data = file.read(_MAX_BYTES + 1)
        if len(data) > _MAX_BYTES:
            return None
        payload = json.loads(data)
        if not isinstance(payload, dict):
            return None

        generated_at = datetime.fromisoformat(payload["generated_at"])
        rss_analyzed = payload.get("rss_analyzed")
        if generated_at.utcoffset() is None or type(rss_analyzed) is not int or rss_analyzed < 1:
            return None

        sections = {key: payload.get(key, "") for key in _SECTIONS}
        if not all(isinstance(value, str) for value in sections.values()):
            return None
        sections = {key: value.strip() for key, value in sections.items()}
        if not any(sections.values()):
            return None
        # A JSON escape can decode to a lone surrogate that cannot be written to UTF-8 HTML.
        "".join(sections.values()).encode("utf-8")
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        return None

    return AIAnalysisResult(
        **sections,
        success=True,
        total_news=rss_analyzed,
        analyzed_news=rss_analyzed,
        rss_count=rss_analyzed,
        rss_analyzed=rss_analyzed,
        include_web_search=False,
        generated_at=generated_at,
    )
