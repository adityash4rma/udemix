# udemiX - Udemy Course Downloader
# Copyright (C) 2026 udemiX contributors
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import re

from .constants import MAX_FILENAME_BYTES


def strip_emojis(s: str) -> str:
    ranges = [
        (0x1F300, 0x1FAFF), (0x2600, 0x27BF), (0x1F000, 0x1F2FF),
        (0x2300, 0x23FF), (0xFE00, 0xFE0F), (0x1F1E6, 0x1F1FF),
    ]
    return "".join(c for c in s if not any(lo <= ord(c) <= hi for lo, hi in ranges) and ord(c) not in (0x200D, 0x20E3))


def collapse_whitespace(s: str) -> str:
    return " ".join(s.split())


def safe_filename(name: str) -> str:
    stripped = strip_emojis(name)
    collapsed = collapse_whitespace(stripped)
    sanitized = re.sub(r'[<>:"/\\|?*]', "", collapsed).strip()
    if not sanitized:
        return "untitled"
    encoded = sanitized.encode("utf-8")
    if len(encoded) <= MAX_FILENAME_BYTES:
        return sanitized
    end = MAX_FILENAME_BYTES
    while end > 0 and (encoded[end] & 0xC0) == 0x80:
        end -= 1
    return encoded[:end].decode("utf-8", errors="ignore").strip()