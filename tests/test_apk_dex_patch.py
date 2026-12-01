import io
import contextlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parents[1] / "bin" / "tools"
sys.path.insert(0, str(TOOLS_DIR))

from apk_dex_patch import cmd_repack, cmd_unpack  # noqa: E402


DEX1 = b"dex\n035\x00" + b"\x01" * 64
DEX2 = b"dex\n035\x00" + b"\x02" * 64
DEX3 = b"dex\n035\x00" + b"\x03" * 64


def write_apk(path, entries):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data, compression in entries:
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = compression
            zf.writestr(info, data)


def entry_offset(info):
    return info.header_offset + 30 + len(info.filename.encode("utf-8")) + len(info.extra)


class ApkDexPatchTests(unittest.TestCase):
    def test_unpack_extracts_all_dex_in_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk = root / "in.apk"
            out = root / "work"
            write_apk(apk, [
                ("classes2.dex", DEX2, zipfile.ZIP_STORED),
                ("classes.dex", DEX1, zipfile.ZIP_STORED),
                ("resources.arsc", b"arsc", zipfile.ZIP_DEFLATED),
            ])
            output = io.StringIO()

            with contextlib.redirect_stdout(output):
                self.assertEqual(cmd_unpack(str(apk), str(out)), 0)

            self.assertEqual(output.getvalue().split(), ["classes.dex", "classes2.dex"])
            self.assertEqual((out / "dex" / "classes.dex").read_bytes(), DEX1)
            self.assertEqual((out / "dex" / "classes2.dex").read_bytes(), DEX2)

    def test_unpack_rejects_non_dex_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk = root / "in.apk"
            write_apk(apk, [("classes.dex", b"not-a-dex", zipfile.ZIP_STORED)])

            self.assertEqual(cmd_unpack(str(apk), str(root / "work")), 1)

    def test_repack_replaces_dex_and_forces_arsc_manifest_stored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk = root / "in.apk"
            out = root / "out.apk"
            work = root / "work"
            (work / "dex").mkdir(parents=True)
            (work / "dex" / "classes.dex").write_bytes(DEX1 + b"new")
            (work / "dex" / "classes2.dex").write_bytes(DEX2 + b"new")
            write_apk(apk, [
                ("classes.dex", DEX1, zipfile.ZIP_STORED),
                ("classes2.dex", DEX2, zipfile.ZIP_STORED),
                ("resources.arsc", b"arsc-data", zipfile.ZIP_DEFLATED),
                ("AndroidManifest.xml", b"manifest-data", zipfile.ZIP_DEFLATED),
                ("res/raw/keep.txt", b"keep", zipfile.ZIP_DEFLATED),
                ("lib/arm64-v8a/libx.so", b"native", zipfile.ZIP_STORED),
            ])

            self.assertEqual(cmd_repack(str(apk), str(work), str(out)), 0)

            with zipfile.ZipFile(out) as zf:
                self.assertIsNone(zf.testzip())
                self.assertEqual(zf.read("classes.dex"), DEX1 + b"new")
                self.assertEqual(zf.read("classes2.dex"), DEX2 + b"new")
                self.assertEqual(zf.read("res/raw/keep.txt"), b"keep")
                for name in ("resources.arsc", "AndroidManifest.xml"):
                    info = zf.getinfo(name)
                    self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                    self.assertEqual(entry_offset(info) % 4, 0, name)
                so_info = zf.getinfo("lib/arm64-v8a/libx.so")
                self.assertEqual(so_info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(entry_offset(so_info) % 4096, 0)

    def test_repack_inserts_dex_missing_from_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk = root / "in.apk"
            out = root / "out.apk"
            work = root / "work"
            (work / "dex").mkdir(parents=True)
            (work / "dex" / "classes.dex").write_bytes(DEX1)
            (work / "dex" / "classes3.dex").write_bytes(DEX3)
            write_apk(apk, [
                ("classes.dex", DEX1, zipfile.ZIP_STORED),
                ("resources.arsc", b"arsc", zipfile.ZIP_DEFLATED),
            ])

            self.assertEqual(cmd_repack(str(apk), str(work), str(out)), 0)

            with zipfile.ZipFile(out) as zf:
                self.assertIn("classes3.dex", zf.namelist())
                info = zf.getinfo("classes3.dex")
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(entry_offset(info) % 4, 0)
                self.assertEqual(zf.read("classes3.dex"), DEX3)

    def test_repack_fails_when_workdir_has_no_dex(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk = root / "in.apk"
            out = root / "out.apk"
            work = root / "work"
            (work / "dex").mkdir(parents=True)
            write_apk(apk, [("classes.dex", DEX1, zipfile.ZIP_STORED)])

            self.assertEqual(cmd_repack(str(apk), str(work), str(out)), 1)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
