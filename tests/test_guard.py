import tempfile
import unittest

from agentwatchdog.guard import AlreadyRunning, single_instance


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def test_second_instance_is_blocked(self):
        with single_instance("daemon", self.dir):
            with self.assertRaises(AlreadyRunning):
                with single_instance("daemon", self.dir):
                    pass

    def test_lock_released_after_exit(self):
        with single_instance("daemon", self.dir):
            pass
        # after the first holder exits, a new one may acquire
        with single_instance("daemon", self.dir):
            pass

    def test_distinct_names_do_not_block(self):
        with single_instance("a", self.dir):
            with single_instance("b", self.dir):
                pass


if __name__ == "__main__":
    unittest.main()
