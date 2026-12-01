#!/usr/bin/env python3
"""Cho phép chụp màn hình ở cửa sổ có FLAG_SECURE (ngân hàng, DRM...).

ROM HyperOS có sẵn hook riêng trong WindowManagerService:

    WindowState.isSecureLocked():
        if (mWmService.getDisableSecureWindows()) return false;   // hook Xiaomi

Vì vậy chỉ cần ép getDisableSecureWindows() luôn trả true là mọi cửa sổ thành
"không secure". Cách này ít rủi ro hơn thay cả isSecureLocked(): không thêm lời
gọi mới, chỉ đổi giá trị trả về của một hook đã tồn tại.

Nếu ROM không có hook đó, script lùi về vá thẳng WindowState.isSecureLocked()
-> false như phương án dự phòng của BugOS-Hyper.

Chạy lặp lại sẽ báo already_patched nhờ marker trong thân method.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


MARKER = "erroros_no_secure_windows"

WMS_REL = Path("com/android/server/wm/WindowManagerService.smali")
WINDOW_STATE_REL = Path("com/android/server/wm/WindowState.smali")

WMS_METHOD_RE = re.compile(
    r"\.method [^\n]*getDisableSecureWindows\(\)Z\n(.*?)\.end method", re.S
)
WINDOW_STATE_METHOD_RE = re.compile(
    r"\.method [^\n]*isSecureLocked\(\)Z\n(.*?)\.end method", re.S
)


def _rewrite(
    source: str,
    pattern: re.Pattern[str],
    value: str,
    note: str,
) -> tuple[str, str]:
    """Thay toàn bộ thân method khớp pattern bằng đúng một lệnh return."""
    match = pattern.search(source)
    if match is None:
        return source, "not_found"

    body = match.group(1)
    if MARKER in body:
        return source, "already_patched"

    replacement = (
        "    .registers 1\n\n"
        f"    # {MARKER}: {note}\n"
        f"    const/4 v0, 0x{value}\n\n"
        "    return v0\n"
    )
    patched = source[: match.start(1)] + replacement + source[match.end(1) :]
    return patched, "patched"


def patch_get_disable_secure_windows(source: str) -> tuple[str, str]:
    """Ép WindowManagerService.getDisableSecureWindows() luôn trả true."""
    return _rewrite(
        source,
        WMS_METHOD_RE,
        "1",
        "luôn trả true -> mọi cửa sổ không còn secure",
    )


def patch_is_secure_locked(source: str) -> tuple[str, str]:
    """Dự phòng: ép WindowState.isSecureLocked() luôn trả false."""
    return _rewrite(
        source,
        WINDOW_STATE_METHOD_RE,
        "0",
        "luôn trả false -> cửa sổ không còn secure",
    )


def _patch_file(path: Path, patcher) -> tuple[str, str]:
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        raise OSError(f"cannot read {path}: {error}") from error

    patched, status = patcher(source)
    if status != "patched":
        return patched, status

    try:
        path.write_text(patched, encoding="utf-8", newline="\n")
    except OSError as error:
        raise OSError(f"cannot write {path}: {error}") from error
    return patched, status


def apply(decompile_dir: Path) -> tuple[str, str | None, Path | None]:
    """Vá WMS trước, lùi về WindowState nếu ROM không có hook.

    Trả về (status, tên class đã xử lý, đường dẫn file).
    """
    decompile_dir = Path(decompile_dir)
    wms = decompile_dir / WMS_REL
    if wms.is_file():
        _, status = _patch_file(wms, patch_get_disable_secure_windows)
        if status in ("patched", "already_patched"):
            return status, "WindowManagerService", wms

    window_state = decompile_dir / WINDOW_STATE_REL
    if window_state.is_file():
        _, status = _patch_file(window_state, patch_is_secure_locked)
        if status in ("patched", "already_patched"):
            return status, "WindowState", window_state

    return "not_found", None, None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(
            f"Usage: {Path(argv[0]).name} <decompile_dir>",
            file=sys.stderr,
        )
        return 2

    root = Path(argv[1])
    if not root.is_dir():
        print(f"SecureShot: không thấy thư mục {root}", file=sys.stderr)
        return 2

    try:
        status, target, _ = apply(root)
    except OSError as error:
        print(f"SecureShot: {error}", file=sys.stderr)
        return 2

    if status == "not_found":
        print("SecureShot: không thấy getDisableSecureWindows/isSecureLocked")
        return 3
    if status == "already_patched":
        print(f"SecureShot: {target} đã vá rồi")
        return 0

    print(f"SecureShot: {target} -> không còn chặn chụp màn hình")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
