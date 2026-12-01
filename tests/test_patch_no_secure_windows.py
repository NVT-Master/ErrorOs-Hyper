import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


COREPATCH_DIR = Path(__file__).resolve().parents[1] / "bin" / "package" / "COREPATCH"
sys.path.insert(0, str(COREPATCH_DIR))

from patch_no_secure_windows import (  # noqa: E402
    apply,
    main,
    patch_get_disable_secure_windows,
    patch_is_secure_locked,
)


WMS_METHOD = """.method public getDisableSecureWindows()Z
    .registers 2
    iget-boolean v0, p0, Lcom/android/server/wm/WindowManagerService;->mDisableSecureWindows:Z
    return v0
.end method
"""

WS_METHOD = """.method boolean isSecureLocked()Z
    .registers 3
    iget v0, p0, Lcom/android/server/wm/WindowState;->mAttrs:I
    and-int/lit16 v0, v0, 0x2000
    if-eqz v0, :cond_0
    const/4 v0, 0x1
    return v0
    :cond_0
    const/4 v0, 0x0
    return v0
.end method
"""


class PatchNoSecureWindowsTests(unittest.TestCase):
    def test_get_disable_secure_windows_returns_true(self):
        patched, status = patch_get_disable_secure_windows(WMS_METHOD)

        self.assertEqual(status, "patched")
        self.assertIn("const/4 v0, 0x1", patched)
        self.assertIn("return v0", patched)
        self.assertIn("erroros_no_secure_windows", patched)
        self.assertNotIn("mDisableSecureWindows", patched)
        self.assertTrue(patched.rstrip().endswith(".end method"))

    def test_get_disable_secure_windows_is_idempotent(self):
        once, first_status = patch_get_disable_secure_windows(WMS_METHOD)
        twice, second_status = patch_get_disable_secure_windows(once)

        self.assertEqual(first_status, "patched")
        self.assertEqual(second_status, "already_patched")
        self.assertEqual(twice, once)

    def test_is_secure_locked_returns_false(self):
        patched, status = patch_is_secure_locked(WS_METHOD)

        self.assertEqual(status, "patched")
        self.assertIn("const/4 v0, 0x0", patched)
        self.assertIn("erroros_no_secure_windows", patched)
        self.assertNotIn("mAttrs", patched)

    def test_missing_method_is_left_unchanged(self):
        source = ".method public unrelated()V\n    return-void\n.end method\n"

        patched, status = patch_get_disable_secure_windows(source)

        self.assertEqual(status, "not_found")
        self.assertEqual(patched, source)

    def test_apply_prefers_window_manager_service(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wm_dir = root / "com" / "android" / "server" / "wm"
            wm_dir.mkdir(parents=True)
            (wm_dir / "WindowManagerService.smali").write_text(WMS_METHOD, encoding="utf-8")
            (wm_dir / "WindowState.smali").write_text(WS_METHOD, encoding="utf-8")

            status, target, path = apply(root)

            self.assertEqual(status, "patched")
            self.assertEqual(target, "WindowManagerService")
            self.assertEqual(path, wm_dir / "WindowManagerService.smali")
            self.assertNotIn(
                "mDisableSecureWindows",
                (wm_dir / "WindowManagerService.smali").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "mAttrs",
                (wm_dir / "WindowState.smali").read_text(encoding="utf-8"),
            )

    def test_apply_falls_back_to_window_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wm_dir = root / "com" / "android" / "server" / "wm"
            wm_dir.mkdir(parents=True)
            (wm_dir / "WindowManagerService.smali").write_text(
                ".method public unrelated()V\n    return-void\n.end method\n",
                encoding="utf-8",
            )
            (wm_dir / "WindowState.smali").write_text(WS_METHOD, encoding="utf-8")

            status, target, _ = apply(root)

            self.assertEqual(status, "patched")
            self.assertEqual(target, "WindowState")

    def test_cli_reports_missing_anchor_with_exit_3(self):
        with tempfile.TemporaryDirectory() as directory:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["patch_no_secure_windows.py", directory])

            self.assertEqual(code, 3)

    def test_cli_patches_decompile_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wm_dir = root / "com" / "android" / "server" / "wm"
            wm_dir.mkdir(parents=True)
            target = wm_dir / "WindowManagerService.smali"
            target.write_text(WMS_METHOD, encoding="utf-8")

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["patch_no_secure_windows.py", str(root)]), 0)
                self.assertEqual(main(["patch_no_secure_windows.py", str(root)]), 0)

            text = target.read_text(encoding="utf-8")
            self.assertEqual(text.count("erroros_no_secure_windows"), 1)
            self.assertIn("const/4 v0, 0x1", text)


if __name__ == "__main__":
    unittest.main()
