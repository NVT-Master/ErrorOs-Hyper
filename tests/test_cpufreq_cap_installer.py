import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "bin"
    / "modfile"
    / "UpdateFile"
    / "System_CPUFreqCap"
    / "update.sh"
)


class CpuFreqCapInstallerTests(unittest.TestCase):
    def test_service_starts_after_post_fs_data_and_boot_completed(self):
        source = SCRIPT.read_text(encoding="utf-8")
        rc_template = source.split('cat > "$DEST_RC" <<\'RC\'\n', 1)[1].split("\nRC\n", 1)[0]

        self.assertIn("on post-fs-data\n    start erroros_cpufreq_cap", rc_template)
        self.assertIn(
            "on property:sys.boot_completed=1\n    start erroros_cpufreq_cap",
            rc_template,
        )


if __name__ == "__main__":
    unittest.main()
