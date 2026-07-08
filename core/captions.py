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

import html as html_mod
import sys
from pathlib import Path
from typing import Optional

import requests

from .utils import safe_filename


def vtt_to_srt(vtt_text: str) -> str:
    content = vtt_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")

    idx = 0
    while idx < len(lines):
        if lines[idx].strip().startswith("WEBVTT"):
            idx += 1
            break
        idx += 1
    else:
        raise ValueError("Not a WEBVTT file")

    output = []
    counter = 0

    while idx < len(lines):
        line = lines[idx].strip()
        idx += 1
        if not line:
            continue
        if line.startswith(("NOTE", "STYLE", "REGION")):
            while idx < len(lines) and lines[idx].strip():
                idx += 1
            continue
        if "-->" not in line:
            if idx < len(lines) and "-->" in lines[idx]:
                line = lines[idx].strip()
                idx += 1
            else:
                continue

        parts = line.split("-->")
        if len(parts) < 2:
            continue
        start_raw = parts[0].strip()
        end_raw = parts[1].strip().split()[0] if parts[1].strip() else ""

        def norm(ts: str) -> Optional[str]:
            ts = ts.replace(",", ".")
            if "." not in ts:
                ts += ".000"
            time_part, ms_part = ts.rsplit(".", 1)
            segs = time_part.split(":")
            if len(segs) == 2:
                h, m, s = "00", segs[0], segs[1]
            elif len(segs) == 3:
                h, m, s = segs
            else:
                return None
            ms = ms_part.ljust(3, "0")[:3]
            return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{ms}"

        start = norm(start_raw)
        end = norm(end_raw)
        if not start or not end:
            continue

        payload = []
        while idx < len(lines) and lines[idx].strip():
            payload.append(html_mod.unescape(lines[idx].strip()))
            idx += 1
        if not payload:
            continue

        counter += 1
        output.append(str(counter))
        output.append(f"{start} --> {end}")
        output.extend(payload)
        output.append("")

    return "\r\n".join(output)


def _dl_one_caption(session: requests.Session, url: str,
                    chap_dir: Path, lec_num: int, title: str, lang: str) -> int:
    base = f"{lec_num:02d} - {safe_filename(title)}.{lang}"
    vtt_path = chap_dir / f"{base}.vtt"
    srt_path = chap_dir / f"{base}.srt"

    if srt_path.exists() and srt_path.stat().st_size > 0:
        return srt_path.stat().st_size

    try:
        r = session.get(url, timeout=30)
        r.raise_for_status()
        text = r.text
        with open(vtt_path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"    [CAPTION] {vtt_path.name}")
        try:
            srt = vtt_to_srt(text)
            with open(srt_path, "w", encoding="utf-8") as f:
                f.write(srt)
            print(f"    [CAPTION] {srt_path.name}")
            if vtt_path.exists():
                vtt_path.unlink()
            return srt_path.stat().st_size
        except Exception as e:
            print(f"    [WARN] VTT->SRT: {e}")
            return 0
    except Exception as e:
        print(f"    [FAIL] caption: {e}")
        return 0


def download_captions(session: requests.Session, tracks: list,
                      chap_dir: Path, lec_num: int, title: str,
                      locale_pref: str = "en") -> int:
    if not tracks:
        return 0

    candidates = []
    for t in tracks:
        if t.get("_class") != "caption":
            continue
        url = t.get("url", "")
        if not url:
            continue
        lid = t.get("locale_id") or t.get("localeId") or ""
        prefix = lid.split("_")[0].lower() if lid else ""
        display = t.get("language") or t.get("srclang") or t.get("label") or ""
        auto = t.get("source", "").lower() == "auto" or "auto" in str(t.get("video_label", "")).lower()
        candidates.append({"url": url, "locale_id": lid, "prefix": prefix, "display": display, "auto": auto})

    if not candidates:
        return 0

    total = 0
    if locale_pref == "all":
        for i, ct in enumerate(candidates):
            lang = safe_filename(ct["display"] or ct["locale_id"] or f"lang{i}")
            total += _dl_one_caption(session, ct["url"], chap_dir, lec_num, title, lang)
        return total

    def pick(key):
        matches = [(i, c) for i, c in enumerate(candidates)
                   if key in (c["locale_id"].lower(), c["prefix"], c["display"].lower())]
        non_auto = [(i, c) for i, c in matches if not c["auto"]]
        return non_auto[0] if non_auto else (matches[0] if matches else None)

    chosen = pick(locale_pref)
    if not chosen:
        chosen = pick("en")
    if not chosen:
        non_auto = [(i, c) for i, c in enumerate(candidates) if not c["auto"]]
        if non_auto:
            chosen = non_auto[0]
        elif candidates:
            chosen = (0, candidates[0])
    if not chosen:
        return 0

    lang = safe_filename(chosen[1]["display"] or chosen[1]["locale_id"] or "en")
    return _dl_one_caption(session, chosen[1]["url"], chap_dir, lec_num, title, lang)