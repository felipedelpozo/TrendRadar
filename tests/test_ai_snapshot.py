"""Exercise the local AI snapshot without a model or network request."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

with patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "True"}):
    from trendradar.__main__ import NewsAnalyzer
    from trendradar.ai.analyzer import AIAnalysisResult
    from trendradar.ai.formatter import render_ai_analysis_html_rich
    from trendradar.ai.snapshot import load_ai_snapshot


_SNAPSHOT = {
    "generated_at": "2026-12-09T12:45:00+01:00",
    "rss_analyzed": 50,
    "core_trends": "Tendencia principal <script>alert('test')</script>",
    "rss_insights": "Novedades de los medios europeos",
}


class AISnapshotTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "ai-analysis.json"

    def test_valid_snapshot_renders_date_and_escapes_text(self):
        self.path.write_text(json.dumps(_SNAPSHOT), encoding="utf-8")
        result = load_ai_snapshot(self.path)

        self.assertTrue(result.success)
        self.assertEqual(result.rss_analyzed, 50)
        with patch.dict(os.environ, {"TREND_RADAR_REPORT_LANG": "es"}):
            markup = render_ai_analysis_html_rich(result)

        self.assertIn('Resumen generado el <time datetime="2026-12-09T12:45:00+01:00">', markup)
        self.assertIn('09/12/2026 12:45 UTC+01:00', markup)
        self.assertIn("&lt;script&gt;", markup)
        self.assertNotIn("<script>", markup)

    def test_missing_and_invalid_snapshots_are_ignored(self):
        self.assertIsNone(load_ai_snapshot(self.path))
        bad_inputs = (
            "{",
            "[]",
            json.dumps({**_SNAPSHOT, "generated_at": "2026-12-09T12:45:00"}),
            json.dumps({**_SNAPSHOT, "rss_analyzed": True}),
            json.dumps({**_SNAPSHOT, "core_trends": ["not plain text"]}),
            json.dumps({**_SNAPSHOT, "core_trends": "\ud800"}),
            json.dumps({**_SNAPSHOT, "core_trends": "", "rss_insights": "  "}),
            json.dumps({**_SNAPSHOT, "core_trends": "a" * 65_536}),
        )
        for content in bad_inputs:
            with self.subTest(length=len(content)):
                self.path.write_text(content, encoding="utf-8")
                self.assertIsNone(load_ai_snapshot(self.path))

    def test_pipeline_uses_snapshot_only_for_html_and_prefers_successful_live_result(self):
        self.path.write_text(json.dumps(_SNAPSHOT), encoding="utf-8")
        analyzer = NewsAnalyzer.__new__(NewsAnalyzer)
        analyzer.ctx = Mock()
        analyzer.ctx.display_mode = "keyword"
        analyzer.ctx.config = {
            "AI_ANALYSIS": {"ENABLED": False},
            "STORAGE": {"FORMATS": {"HTML": True}},
            "ENABLE_CRAWLER": False,
            "SHOW_VERSION_UPDATE": False,
        }
        analyzer.frequency_file = None
        analyzer.filter_method = "keyword"
        analyzer.report_mode = "current"
        analyzer._rss_total_count = 1
        analyzer._rss_source_total = 1
        analyzer._rss_source_failed = 0
        analyzer._search_total_count = 0
        analyzer._search_topic_total = 0
        analyzer._search_topic_failed = 0
        rss_items = [{"count": 1}]

        with (
            patch.dict(os.environ, {"TREND_RADAR_AI_SNAPSHOT": str(self.path)}),
            patch.object(analyzer, "_run_ai_analysis") as live_analysis,
        ):
            pipeline_result = analyzer._run_analysis_pipeline({}, "current", {}, {}, [], [], {}, rss_items=rss_items)
            live_analysis.assert_not_called()
            self.assertIsNone(pipeline_result[2])
            self.assertEqual(analyzer.ctx.generate_html.call_args.kwargs["ai_analysis"].rss_analyzed, 50)

            analyzer.ctx.config["AI_ANALYSIS"]["ENABLED"] = True
            live_analysis.return_value = AIAnalysisResult(core_trends="Live result", success=True)
            analyzer._run_analysis_pipeline({}, "current", {}, {}, [], [], {}, rss_items=rss_items)
            self.assertIs(analyzer.ctx.generate_html.call_args.kwargs["ai_analysis"], live_analysis.return_value)


if __name__ == "__main__":
    unittest.main()
