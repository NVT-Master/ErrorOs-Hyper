#!/usr/bin/env python3
"""Guard Android 17's provider-authority split against a null authority."""

from __future__ import annotations

import re
import sys
from pathlib import Path


MARKER = ":gms_authority_null_fix"
METHOD_RE = re.compile(
    r"^[ \t]*\.method[^\n]*installProviderAuthoritiesLocked\([^\n]*"
    r".*?^[ \t]*\.end method",
    re.MULTILINE | re.DOTALL,
)
AUTHORITY_RE = re.compile(
    r"^([ \t]*)iget-object[ \t]+(v\d+),\s*v\d+,\s*"
    r"Landroid/content/pm/ProviderInfo;->authority:Ljava/lang/String;",
    re.MULTILINE,
)
DELIMITER_RE = re.compile(
    r"^([ \t]*)const-string[ \t]+(v\d+),\s*\";\"[ \t]*$",
    re.MULTILINE,
)


def patch_smali(source: str) -> tuple[str, str]:
    """Return patched smali and a status: patched, already_patched, or not_found."""
    method_match = METHOD_RE.search(source)
    if method_match is None:
        return source, "not_found"

    method = method_match.group(0)
    if MARKER in method:
        return source, "already_patched"

    authority_match = AUTHORITY_RE.search(method)
    if authority_match is None:
        return source, "not_found"

    delimiter_match = DELIMITER_RE.search(method, authority_match.end())
    if delimiter_match is None:
        return source, "not_found"

    authority_register = authority_match.group(2)
    delimiter_register = delimiter_match.group(2)
    split_call = re.compile(
        rf"^[ \t]*invoke-virtual(?:/range)?[ \t]+\{{[ \t]*"
        rf"{re.escape(authority_register)}[ \t]*,[ \t]*"
        rf"{re.escape(delimiter_register)}[ \t]*\}}[ \t]*,[ \t]*"
        r"Ljava/lang/String;->split\(Ljava/lang/String;\)\[Ljava/lang/String;[ \t]*$",
        re.MULTILINE,
    )
    if split_call.search(method, delimiter_match.end()) is None:
        return source, "not_found"

    authority_indent = authority_match.group(1)
    delimiter_indent = delimiter_match.group(1)
    line_end = method.find("\n", authority_match.end())
    if line_end < 0:
        return source, "not_found"

    insertion = (
        f"{authority_indent}if-nez {authority_register}, {MARKER}\n"
        f'{delimiter_indent}const-string {authority_register}, ""\n'
        f"{delimiter_indent}{MARKER}\n"
    )
    patched_method = method[: line_end + 1] + insertion + method[line_end + 1 :]
    patched = (
        source[: method_match.start()]
        + patched_method
        + source[method_match.end() :]
    )
    return patched, "patched"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"Usage: {Path(argv[0]).name} <ActivityThread.smali>", file=sys.stderr)
        return 2

    path = Path(argv[1])
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        print(f"GMS authority: cannot read {path}: {error}", file=sys.stderr)
        return 2

    patched, status = patch_smali(source)
    if status == "patched":
        try:
            path.write_text(patched, encoding="utf-8", newline="\n")
        except OSError as error:
            print(f"GMS authority: cannot write {path}: {error}", file=sys.stderr)
            return 2
        print("GMS authority: null guard added")
        return 0
    if status == "already_patched":
        print("GMS authority: already patched")
        return 0

    print("GMS authority: expected method/authority/split pattern not found")
    return 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
