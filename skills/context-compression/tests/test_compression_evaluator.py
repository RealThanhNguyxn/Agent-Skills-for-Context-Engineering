import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = (
    Path(__file__).resolve().parents[1] / "scripts" / "compression_evaluator.py"
)
MODULE_SPEC = importlib.util.spec_from_file_location(
    "compression_evaluator", MODULE_PATH
)
if MODULE_SPEC is None or MODULE_SPEC.loader is None:
    raise RuntimeError(f"Unable to load compression_evaluator.py from {MODULE_PATH}")
COMPRESSION_EVALUATOR = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(COMPRESSION_EVALUATOR)


class CompressionEvaluatorTests(unittest.TestCase):
    def test_json_ground_truth_terms_score_when_response_mentions_artifacts(
        self,
    ) -> None:
        evaluator = COMPRESSION_EVALUATOR.CompressionEvaluator()

        rich_score = evaluator._heuristic_score(
            {"id": "artifact_files_modified"},
            "We modified src/app.py and updated README.md during the session.",
            '[{"path": "src/app.py", "operation": "modified"}, {"path": "README.md", "operation": "updated"}]',
        )
        poor_score = evaluator._heuristic_score(
            {"id": "artifact_files_modified"},
            "We changed some files but I do not remember which ones.",
            '[{"path": "src/app.py", "operation": "modified"}, {"path": "README.md", "operation": "updated"}]',
        )

        self.assertGreater(rich_score, poor_score)
        self.assertGreaterEqual(rich_score, 4.0)

    def test_plain_text_ground_truth_still_uses_substring_match(self) -> None:
        evaluator = COMPRESSION_EVALUATOR.CompressionEvaluator()

        exact_score = evaluator._heuristic_score(
            {"id": "continuity_work_state"},
            "Next: fix the websocket timeout before rerunning tests.",
            "fix the websocket timeout",
        )
        missing_score = evaluator._heuristic_score(
            {"id": "continuity_work_state"},
            "Next: inspect logs again.",
            "fix the websocket timeout",
        )

        self.assertGreater(exact_score, missing_score)


class StructuredSummarizerTests(unittest.TestCase):
    def test_modified_files_are_not_read_only_across_spans(self) -> None:
        read_span = "Read src/session/cache.py\nRead config/redis.toml"
        modified_span = "Modified src/session/cache.py: Reuse the connection pool."

        for spans in [(read_span, modified_span), (modified_span, read_span)]:
            with self.subTest(spans=spans):
                summarizer = COMPRESSION_EVALUATOR.StructuredSummarizer()
                summarizer.update_from_span(spans[0])
                summary = summarizer.update_from_span(spans[1])

                self.assertIn(
                    "## Files Modified\n- src/session/cache.py: Reuse the connection pool.\n\n",
                    summary,
                )
                self.assertIn(
                    "## Files Read (Not Modified)\n- config/redis.toml\n\n",
                    summary,
                )


if __name__ == "__main__":
    unittest.main()
