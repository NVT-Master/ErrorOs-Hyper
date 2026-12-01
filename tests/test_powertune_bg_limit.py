import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "modfile" / "UpdateFile" / "PowerTune" / "update.sh"

class PowerTuneBgLimitTests(unittest.TestCase):
    def test_installs_init_hook_for_activity_manager_cached_processes(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("erroros_bg_apps_limit", source)
        self.assertIn("cmd device_config put activity_manager max_cached_processes", source)
        self.assertIn("on property:sys.boot_completed=1", source)

if __name__ == "__main__":
    unittest.main()
