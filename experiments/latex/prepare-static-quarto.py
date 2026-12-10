"""Prepare standalone Quarto code fences for a static Pandoc corpus render."""

import re
import sys


FENCE = re.compile(rb"(?P<indent> {0,3})(?P<marker>`{3,}|~{3,})(?P<info>[^\r\n]*)(?:\r?\n)?")
LANGUAGE = re.compile(rb"[ \t]*\{([A-Za-z][A-Za-z0-9_+-]*)\}[ \t]*")


def prepare(source):
    lines = source.splitlines(keepends=True)
    if not lines:
        return source
    frontmatter = lines[0].removeprefix(b"\xef\xbb\xbf").rstrip(b"\r\n") == b"---"
    opening = None
    for index, line in enumerate(lines):
        if frontmatter:
            if index > 0 and line.rstrip(b"\r\n") in (b"---", b"..."):
                frontmatter = False
            continue
        fence = FENCE.fullmatch(line)
        if fence is None:
            continue
        marker, info = fence["marker"], fence["info"]
        if opening is None:
            if not marker.startswith(b"`") or b"`" not in info:
                opening = (index, fence)
            continue

        start, opener = opening
        original_marker = opener["marker"]
        if not marker.startswith(original_marker) or info.strip():
            continue
        opening = None
        language = LANGUAGE.fullmatch(opener["info"])
        separated_before = start == 0 or not lines[start - 1].strip()
        separated_after = index + 1 == len(lines) or not lines[index + 1].strip()
        if language and not opener["indent"] and separated_before and separated_after:
            offset = opener.start("info") + language.start(1)
            lines[start] = lines[start][:offset] + b"." + lines[start][offset:]
    return b"".join(lines)


if __name__ == "__main__":
    sys.stdout.buffer.write(prepare(sys.stdin.buffer.read()))
