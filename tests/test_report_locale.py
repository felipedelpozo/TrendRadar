"""Report translations apply to the UI without rewriting publisher content."""

import os
import unittest
from datetime import datetime
from unittest.mock import patch

with patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "True"}):
    from trendradar.ai.analyzer import AIAnalysisResult
    from trendradar.report.html import prepare_html_for_email, render_html_content
    from trendradar.report.rss_html import render_rss_html_content


TITLE = "全部 · 本次新增热点"
URL = "https://example.org/news?x=1&search=全部"


def _get_time():
    return datetime(2026, 12, 8, 10, 30)


def _item():
    return {
        "title": TITLE,
        "source_name": "Fuente europea",
        "feed_name": "Fuente europea",
        "url": URL,
        "summary": "Un resumen sin modificar.",
        "author": "Inés",
        "count": 2,
        "ranks": [4, 2],
        "is_new": True,
        "rank_timeline": [
            {"time": "10:00", "rank": 4},
            {"time": "10:30", "rank": 2},
        ],
    }


def _render_report(**kwargs):
    stats = [{"word": "Europa", "count": 1, "titles": [_item()]}]
    report_data = {
        "stats": stats,
        "new_titles": [],
        "failed_ids": [],
        "rss_source_total": 1,
        "rss_matched_count": 1,
        "rss_total_count": 1,
    }
    return render_html_content(
        report_data, 1, "current", get_time_func=_get_time, rss_items=stats, **kwargs
    )


class ReportLocaleTests(unittest.TestCase):
    @patch.dict(os.environ, {"TREND_RADAR_REPORT_LANG": "es"})
    def test_interactive_report_translates_labels_and_script(self):
        report = _render_report()
        self.assertIn('<html lang="es">', report)
        self.assertIn("<title>Radar de noticias</title>", report)
        self.assertIn('aria-label="Borrar búsqueda"', report)
        self.assertIn('aria-label="Ver historial de posiciones"', report)
        self.assertIn('aria-label="Copiar titular y enlace"', report)
        self.assertIn(">Actualizaciones RSS<", report)
        self.assertIn(">1 artículo<", report)
        self.assertIn(">08/12 10:30<", report)
        self.assertIn(">NUEVO<", report)
        self.assertIn("badgeText = 'Primer registro'", report)
        self.assertIn(TITLE, report)
        self.assertIn('x=1&amp;search=全部"', report)
        self.assertNotIn("<title>热点新闻分析</title>", report)

    @patch.dict(os.environ, {"TREND_RADAR_REPORT_LANG": "es"})
    def test_rss_only_report_translates_export_and_attribution(self):
        report = render_rss_html_content([_item()], 1, get_time_func=_get_time)
        self.assertIn('<html lang="es">', report)
        self.assertIn("<title>Artículos de las fuentes RSS</title>", report)
        self.assertIn(">Guardar como imagen<", report)
        self.assertIn(">1 artículo<", report)
        self.assertIn(">08/12 10:30<", report)
        self.assertIn(">Por Inés<", report)
        self.assertIn(TITLE, report)
        self.assertIn('x=1&amp;search=全部"', report)

    @patch.dict(os.environ, {"TREND_RADAR_REPORT_LANG": "es"})
    def test_ai_labels_and_email_are_localized_without_translating_generated_text(self):
        report = _render_report(ai_analysis=AIAnalysisResult(success=True, core_trends=TITLE))
        self.assertIn('title="Copiar todo el análisis de IA"', report)
        self.assertIn(">Tendencias principales<", report)
        self.assertIn(TITLE, report)
        email = prepare_html_for_email(report)
        self.assertIn('<html lang="es">', email)
        self.assertIn(">Tendencias principales<", email)
        self.assertNotIn("<script", email)

    @patch.dict(os.environ, {"TREND_RADAR_REPORT_LANG": ""})
    def test_default_preserves_upstream_language(self):
        report = _render_report()
        rss_report = render_rss_html_content([_item()], 1, get_time_func=_get_time)
        self.assertIn("<title>热点新闻分析</title>", report)
        self.assertIn("<title>RSS 订阅内容</title>", rss_report)
        self.assertIn(">1 条<", report)
        self.assertIn(">12-08 10:30<", report)
        self.assertNotIn('<html lang="es">', report)


if __name__ == "__main__":
    unittest.main()
