import unittest

from agentwatchdog.session import COMPACT, KEEP, ROTATE, Metrics, Thresholds, decide


class SessionPolicyTest(unittest.TestCase):
    def test_fresh_session_keeps(self):
        d = decide(Metrics(ctx_tokens=10_000, turns=5, age_days=0.2, cost_per_day_usd=0.5))
        self.assertEqual(d.action, KEEP)

    def test_inflight_session_compacts_near_ctx_limit(self):
        # 85% of 100k -> soft warn -> COMPACT, not ROTATE
        d = decide(Metrics(ctx_tokens=85_000))
        self.assertEqual(d.action, COMPACT)

    def test_ctx_limit_forces_rotate(self):
        d = decide(Metrics(ctx_tokens=100_000))
        self.assertEqual(d.action, ROTATE)
        self.assertIn("ctx", " ".join(d.reasons))

    def test_age_alone_forces_rotate(self):
        d = decide(Metrics(ctx_tokens=1_000, age_days=7.0))
        self.assertEqual(d.action, ROTATE)

    def test_cost_ceiling_forces_rotate(self):
        d = decide(Metrics(cost_per_day_usd=6.0))
        self.assertEqual(d.action, ROTATE)
        self.assertIn("cost", " ".join(d.reasons))

    def test_compaction_count_forces_rotate(self):
        # session being compacted >2x/day means it is thrashing -> rotate
        d = decide(Metrics(compactions_per_day=2.5))
        self.assertEqual(d.action, ROTATE)

    def test_custom_thresholds_respected(self):
        t = Thresholds(max_ctx_tokens=1_000, compact_at_ratio=0.9)
        self.assertEqual(decide(Metrics(ctx_tokens=950), t).action, COMPACT)
        self.assertEqual(decide(Metrics(ctx_tokens=1_000), t).action, ROTATE)

    def test_rotate_reports_all_breached_axes(self):
        d = decide(Metrics(ctx_tokens=120_000, turns=300, age_days=9))
        self.assertEqual(d.action, ROTATE)
        self.assertEqual(len(d.reasons), 3)


if __name__ == "__main__":
    unittest.main()
