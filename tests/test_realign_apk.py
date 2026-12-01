import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parents[1] / "bin" / "tools"
sys.path.insert(0, str(TOOLS_DIR))

from realign_apk import realign  # noqa: E402


def build_apk(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        entry = zipfile.ZipInfo("resources.arsc")
        entry.compress_type = zipfile.ZIP_STORED
        archive.writestr(entry, b"ARSC" * 50)

        entry = zipfile.ZipInfo("lib/arm64-v8a/libdemo.so")
        entry.compress_type = zipfile.ZIP_STORED
        archive.writestr(entry, b"\x7fELF" + b"x" * 5000)

        entry = zipfile.ZipInfo("classes.dex")
        entry.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(entry, b"dex\n035\x00" + b"y" * 2000)

        entry = zipfile.ZipInfo("res/layout/main.xml")
        entry.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(entry, b"<x/>")


def data_offsets(path: Path) -> dict[str, int]:
    """Đọc offset data thật từ local header của từng entry."""
    offsets = {}
    with open(path, "rb") as handle:
        blob = handle.read()
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            nlen, elen = struct.unpack_from("<HH", blob, info.header_offset + 26)
            offsets[info.filename] = info.header_offset + 30 + nlen + elen
    return offsets


class RealignApkTests(unittest.TestCase):
    def test_so_is_page_aligned_and_arsc_is_4_byte_aligned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / "in.apk"
            dst = root / "out.apk"
            build_apk(src)

            entries, size = realign(src, dst)

            offsets = data_offsets(dst)
            self.assertEqual(entries, 4)
            self.assertGreater(size, 0)
            self.assertEqual(offsets["lib/arm64-v8a/libdemo.so"] % 4096, 0)
            self.assertEqual(offsets["resources.arsc"] % 4, 0)

    def test_entries_order_method_and_content_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / "in.apk"
            dst = root / "out.apk"
            build_apk(src)

            realign(src, dst)

            with zipfile.ZipFile(src) as before, zipfile.ZipFile(dst) as after:
                self.assertEqual(
                    [i.filename for i in before.infolist()],
                    [i.filename for i in after.infolist()],
                )
                for old, new in zip(before.infolist(), after.infolist()):
                    self.assertEqual(old.compress_type, new.compress_type)
                    self.assertEqual(before.read(old.filename), after.read(new.filename))
                self.assertIsNone(after.testzip())

    def test_realign_is_stable_on_already_aligned_apk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / "in.apk"
            once = root / "once.apk"
            twice = root / "twice.apk"
            build_apk(src)

            realign(src, once)
            realign(once, twice)

            offsets = data_offsets(twice)
            self.assertEqual(offsets["lib/arm64-v8a/libdemo.so"] % 4096, 0)
            self.assertEqual(offsets["resources.arsc"] % 4, 0)
            with zipfile.ZipFile(once) as a, zipfile.ZipFile(twice) as b:
                self.assertEqual(
                    [i.filename for i in a.infolist()],
                    [i.filename for i in b.infolist()],
                )


if __name__ == "__main__":
    unittest.main()
