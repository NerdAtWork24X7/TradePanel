"""The app holds the plugin's stdin open: EOF means the app is gone.

The plugin must stop even when it never reached the app's hub (a crash during
startup leaves it retrying a connection nobody serves).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ParentWatchTest(unittest.TestCase):
    def start(self) -> subprocess.Popen[bytes]:
        env = {
            **os.environ,
            # Nothing listens here: the plugin stays in its connect-retry loop,
            # exactly the state a crash during startup leaves behind.
            "OPENTRADER_PLUGIN_ADDR": "127.0.0.1:1",
            "OPENTRADER_PLUGIN_TOKEN": "test",
            "OPENTRADER_PLUGIN_PARENT_WATCH": "1",
        }
        return subprocess.Popen(
            [sys.executable, str(ROOT / "plugin.py"), "--venue", "binance"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )

    def test_closing_stdin_stops_the_plugin(self):
        process = self.start()
        try:
            time.sleep(0.5)
            self.assertIsNone(process.poll(), "the plugin exited before the app went away")
        finally:
            assert process.stdin is not None
            process.stdin.close()
        self.assertEqual(process.wait(timeout=10), 0)


if __name__ == "__main__":
    unittest.main()
