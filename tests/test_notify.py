import os
import tempfile
import unittest

from agentwatchdog.notify import ESCALATE, RECOVERY, SEND, SUPPRESS, decide


class NotifyGateTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        os.unlink(self.path)  # start from no state
        self.t = 1_000_000.0

    def tearDown(self):
        if os.path.exists(self.path):
            os.unlink(self.path)

    def _d(self, level, now):
        return decide(self.path, "svc", level, now=now, cooldown_min=30, escalate_h=4)

    def test_first_alert_sends(self):
        self.assertEqual(self._d("alert", self.t)["action"], SEND)

    def test_repeat_within_cooldown_suppressed(self):
        self._d("alert", self.t)
        self.assertEqual(self._d("alert", self.t + 60)["action"], SUPPRESS)

    def test_repeat_after_cooldown_sends_again(self):
        self._d("alert", self.t)
        # 31 minutes later, still under escalation horizon (4h) -> plain resend
        self.assertEqual(self._d("alert", self.t + 31 * 60)["action"], SEND)

    def test_escalates_when_unresolved(self):
        self._d("alert", self.t)
        # first tick crosses 4h -> escalate
        self.assertEqual(self._d("alert", self.t + 4 * 3600 + 1)["action"], ESCALATE)

    def test_recovery_after_firing_emits_once(self):
        self._d("alert", self.t)
        self.assertEqual(self._d("ok", self.t + 60)["action"], RECOVERY)
        # second ok should be silent (already recovered)
        self.assertEqual(self._d("ok", self.t + 120)["action"], SUPPRESS)

    def test_ok_without_prior_alert_is_silent(self):
        self.assertEqual(self._d("ok", self.t)["action"], SUPPRESS)

    def test_recovery_then_new_alert_sends(self):
        self._d("alert", self.t)
        self._d("ok", self.t + 60)
        self.assertEqual(self._d("alert", self.t + 120)["action"], SEND)

    def test_state_persists_across_calls(self):
        self._d("alert", self.t)
        # a brand-new decide() reading the file must remember the cooldown
        self.assertEqual(self._d("alert", self.t + 10)["action"], SUPPRESS)


if __name__ == "__main__":
    unittest.main()
