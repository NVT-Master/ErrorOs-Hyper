import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


COREPATCH_DIR = Path(__file__).resolve().parents[1] / "bin" / "package" / "COREPATCH"
sys.path.insert(0, str(COREPATCH_DIR))

from patch_gms_authority_a17 import main, patch_smali  # noqa: E402


METHOD = """.method private installProviderAuthoritiesLocked(Landroid/app/ContentProviderHolder;)V
    .locals 2
    iget-object v0, v1, Landroid/app/ContentProviderHolder;->info:Landroid/content/pm/ProviderInfo;
    iget-object v0, v0, Landroid/content/pm/ProviderInfo;->authority:Ljava/lang/String;
    const-string v1, ";"
    invoke-virtual {v0, v1}, Ljava/lang/String;->split(Ljava/lang/String;)[Ljava/lang/String;
    move-result-object v1
    return-void
.end method
"""


class PatchGmsAuthorityA17Tests(unittest.TestCase):
    def test_null_authority_is_replaced_before_split(self):
        patched, status = patch_smali(METHOD)

        self.assertEqual(status, "patched")
        self.assertIn("if-nez v0, :gms_authority_null_fix", patched)
        self.assertIn('const-string v0, ""\n    :gms_authority_null_fix', patched)
        self.assertLess(
            patched.index('const-string v0, ""'),
            patched.index('invoke-virtual {v0, v1}, Ljava/lang/String;->split'),
        )

    def test_patch_is_idempotent(self):
        once, first_status = patch_smali(METHOD)
        twice, second_status = patch_smali(once)

        self.assertEqual(first_status, "patched")
        self.assertEqual(second_status, "already_patched")
        self.assertEqual(twice, once)

    def test_cli_writes_patch_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ActivityThread.smali"
            path.write_text(METHOD, encoding="utf-8")
            output = io.StringIO()
            argv = ["patch_gms_authority_a17.py", str(path)]

            with contextlib.redirect_stdout(output):
                self.assertEqual(main(argv), 0)
            patched = path.read_text(encoding="utf-8")

            with contextlib.redirect_stdout(output):
                self.assertEqual(main(argv), 0)

            self.assertEqual(patch_smali(patched)[1], "already_patched")
            self.assertEqual(path.read_text(encoding="utf-8"), patched)

    def test_missing_target_method_is_left_unchanged(self):
        source = ".method public unrelated()V\n    return-void\n.end method\n"

        patched, status = patch_smali(source)

        self.assertEqual(status, "not_found")
        self.assertEqual(patched, source)

    def test_missing_split_anchor_is_left_unchanged(self):
        source = METHOD.replace(
            '    invoke-virtual {v0, v1}, Ljava/lang/String;->split(Ljava/lang/String;)[Ljava/lang/String;\n',
            "    invoke-virtual {v0}, Ljava/lang/String;->length()I\n",
        )

        patched, status = patch_smali(source)

        self.assertEqual(status, "not_found")
        self.assertEqual(patched, source)


if __name__ == "__main__":
    unittest.main()
