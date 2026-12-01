import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


PATCH_DIR = (
    Path(__file__).resolve().parents[1]
    / "bin" / "package" / "NOTIFICATION_FIX" / "A17"
)
sys.path.insert(0, str(PATCH_DIR))

from patch_systemui_whitelist import main, patch_smali  # noqa: E402


FIELD = "Lcom/miui/systemui/notification/NotificationSettingsManager;->USE_WHITE_LISTS:Z"
METHOD = f""".method static constructor <clinit>()V
    .locals 2
    invoke-static {{}}, Lcom/miui/systemui/notification/NotificationSettingsManager;->isInternationalBuild()Z
    move-result v0
    xor-int/lit8 v0, v0, 0x1
    sput-boolean v0, {FIELD}
    return-void
.end method
"""


class PatchSystemUIWhitelistTests(unittest.TestCase):
    def test_forces_use_white_lists_false(self):
        patched, status = patch_smali(METHOD)

        self.assertEqual(status, "patched")
        self.assertIn(f'const/16 v0, 0x0\n    sput-boolean v0, {FIELD}', patched)
        self.assertNotIn("const/4 v0, 0x0", patched)

    def test_patch_is_idempotent(self):
        once, first_status = patch_smali(METHOD)
        twice, second_status = patch_smali(once)

        self.assertEqual(first_status, "patched")
        self.assertEqual(second_status, "already_patched")
        self.assertEqual(twice, once)

    def test_high_register_is_patched_with_const16(self):
        source = METHOD.replace("sput-boolean v0,", "sput-boolean v16,")

        patched, status = patch_smali(source)

        self.assertEqual(status, "patched")
        self.assertIn(f'const/16 v16, 0x0\n    sput-boolean v16, {FIELD}', patched)

    def test_missing_field_is_left_unchanged(self):
        source = METHOD.replace(FIELD, "Lcom/other/Thing;->OTHER:Z")

        patched, status = patch_smali(source)

        self.assertEqual(status, "not_found")
        self.assertEqual(patched, source)

    def test_second_write_is_patched_even_if_first_already_is(self):
        already = METHOD.replace(
            f"    sput-boolean v0, {FIELD}",
            f'    const/16 v0, 0x0\n    sput-boolean v0, {FIELD}',
        )
        source = already + "\n" + METHOD

        patched, status = patch_smali(source)

        self.assertEqual(status, "patched")
        self.assertEqual(patched.count(f"const/16 v0, 0x0\n    sput-boolean v0, {FIELD}"), 2)

    def test_cli_writes_patch_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "NotificationSettingsManager.smali"
            path.write_text(METHOD, encoding="utf-8")
            output = io.StringIO()
            argv = ["patch_systemui_whitelist.py", str(path)]

            with contextlib.redirect_stdout(output):
                self.assertEqual(main(argv), 0)
            patched = path.read_text(encoding="utf-8")

            with contextlib.redirect_stdout(output):
                self.assertEqual(main(argv), 0)

            self.assertEqual(patch_smali(patched)[1], "already_patched")
            self.assertEqual(path.read_text(encoding="utf-8"), patched)


if __name__ == "__main__":
    unittest.main()
