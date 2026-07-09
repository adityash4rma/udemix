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

import os
import re
import subprocess
from pathlib import Path
from typing import Optional

import requests

from .constants import USER_AGENT
from .course import refresh_lecture_asset
from .utils import safe_filename


def download_file(session: requests.Session, url: str, dest: Path) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    try:
        r = session.get(url, stream=True, timeout=600)
        r.raise_for_status()
        total = 0
        with open(part, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
                    total += len(chunk)
        part.rename(dest)
        return total
    except Exception:
        if part.exists():
            part.unlink()
        raise


class DrmEncryptedError(Exception):
    """HLS stream is FairPlay/DRM encrypted and cannot be decrypted by ffmpeg."""


def _hls_looks_encrypted(hls_url: str, stderr: str) -> bool:
    if "/cbcs/" in hls_url:
        return True
    s = stderr or ""
    if "data:text/plain;base64" in s and "key file" in s:
        return True
    if "EXT-X-KEY" in s and ("data:" in s or "fairplay" in s.lower()):
        return True
    return False


def download_hls_video(session: requests.Session, hls_url: str, dest: Path) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["ffmpeg", "-y",
             "-user_agent", USER_AGENT,
             "-headers", f"Referer: https://www.udemy.com/\r\n",
             "-i", hls_url,
             "-c", "copy",
             "-bsf:a", "aac_adtstoasc",
             str(dest)],
            capture_output=True, text=True, timeout=3600,
            check=True,
        )
        return os.path.getsize(dest)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg not found. Install ffmpeg (apt install ffmpeg / brew install ffmpeg)")
    except subprocess.CalledProcessError as e:
        stderr = e.stderr or ""
        if _hls_looks_encrypted(hls_url, stderr):
            raise DrmEncryptedError(hls_url)
        tail = stderr.strip().splitlines()[-15:]
        raise RuntimeError("ffmpeg failed (exit %s):\n%s" % (e.returncode, "\n".join(tail)))


def pick_best_source(sources: list[dict], target: Optional[int] = None) -> Optional[dict]:
    if not sources:
        return None
    if target:
        return min(sources, key=lambda s: abs((s.get("height") or 0) - target))
    return max(sources, key=lambda s: s.get("height") or 0)


def download_video(session: requests.Session, portal: str, course_id: int,
                    lecture: dict, chap_dir: Path, lec_num: int,
                    target_quality: Optional[int] = None) -> tuple[int, bool]:
    lec_id = lecture["id"]
    title = lecture["title"]
    asset = lecture.get("asset") or {}

    fname = f"{lec_num:02d} - {safe_filename(title)}.mp4"
    fpath = chap_dir / fname
    if fpath.exists() and fpath.stat().st_size > 0:
        print(f"    [SKIP] {fname}")
        return 0, False

    fresh = refresh_lecture_asset(session, portal, course_id, lec_id)
    if fresh:
        asset = fresh

    drm_signaled = (
        asset.get("media_license_token") is not None or
        asset.get("course_is_drmed", False) is True
    )

    su = asset.get("stream_urls") or {}
    videos = su.get("Video") or []
    if not videos:
        for v in su.values():
            if isinstance(v, list):
                videos = v
                break
    if videos:
        parsed = []
        for v in videos:
            url = v.get("file") or v.get("url") or ""
            if not url:
                continue
            label = v.get("label", "0")
            if label.lower() == "audio":
                continue
            h = 0
            dl = re.sub(r"\D", "", label)
            if dl:
                h = int(dl)
            parsed.append({"url": url, "height": h, "is_hls": ".m3u8" in url})
        best = pick_best_source(parsed, target_quality)
        if best:
            print(f"    [DL] {title} ({best['height']}p @ stream_urls)")
            if best["is_hls"]:
                try:
                    return download_hls_video(session, best["url"], fpath), False
                except DrmEncryptedError:
                    print(f"    [DRM] {title} (FairPlay/CBCS encrypted HLS, skipping)")
                    return 0, True
                except RuntimeError as e:
                    print(f"    [FAIL] {title}: {e}")
                    return 0, False
            return download_file(session, best["url"], fpath), False

    du = asset.get("download_urls") or {}
    dvideos = du.get("Video") or []
    if dvideos:
        for v in dvideos:
            url = v.get("file") or ""
            if url:
                print(f"    [DL] {title} @ download_urls")
                return download_file(session, url, fpath), False

    ms = asset.get("media_sources") or []
    mp4_entries = []
    hls_url = None
    for s in ms:
        src = s.get("src") or ""
        t = s.get("type") or ""
        if not src:
            continue
        if t == "video/mp4":
            label = s.get("label", "0")
            h = int(re.sub(r"\D", "", label)) if re.sub(r"\D", "", label) else 0
            mp4_entries.append({"url": src, "height": h})
        elif t == "application/x-mpegURL" and not hls_url:
            hls_url = src

    if mp4_entries:
        best = pick_best_source(mp4_entries, target_quality)
        if best:
            print(f"    [DL] {title} ({best['height']}p @ media_sources/mp4)")
            return download_file(session, best["url"], fpath), False
    if hls_url:
        print(f"    [DL] {title} (HLS @ media_sources)")
        try:
            return download_hls_video(session, hls_url, fpath), False
        except DrmEncryptedError:
            print(f"    [DRM] {title} (FairPlay/CBCS encrypted HLS, skipping)")
            return 0, True
        except RuntimeError as e:
            print(f"    [FAIL] {title}: {e}")
            return 0, False

    if drm_signaled:
        print(f"    [DRM] {title} (DRM-protected, skipping)")
        return 0, True

    print(f"    [WARN] No video sources for '{title}'")
    return 0, False


def download_article(asset: dict, chap_dir: Path, lec_num: int, title: str):
    body = asset.get("body", "")
    if not body:
        return
    fname = f"{lec_num:02d} - {safe_filename(title)}.html"
    fpath = chap_dir / fname
    if fpath.exists() and fpath.stat().st_size > 0:
        return
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"    [ARTICLE] {fname}")


def download_asset_file(session: requests.Session, asset: dict,
                        chap_dir: Path, lec_num: int, title: str) -> int:
    du = asset.get("download_urls")
    if not du:
        return 0
    url = None
    for _k, v in du.items():
        if isinstance(v, list) and v:
            url = v[0].get("file")
            if url:
                break
    if not url:
        return 0

    filename = asset.get("filename", "")
    base = safe_filename(filename) if filename else safe_filename(title)
    fname = f"{lec_num:02d} - {base}"
    ext = os.path.splitext(url)[1]
    if ext and not fname.endswith(ext) and len(fname + ext) < 250:
        fname += ext
    fpath = chap_dir / fname
    if fpath.exists() and fpath.stat().st_size > 0:
        return 0
    try:
        sz = download_file(session, url, fpath)
        print(f"    [FILE] {fpath.name}")
        return sz
    except Exception as e:
        print(f"    [FAIL] {fname}: {e}")
        return 0


def download_supplementary(session: requests.Session, supp_list: list,
                           chap_dir: Path, lec_num: int):
    for supp in supp_list or []:
        atype = (supp.get("asset_type") or "").lower()
        title = supp.get("title", "")
        filename = supp.get("filename", "")

        if atype == "externallink":
            ext_url = supp.get("external_url", "")
            if not ext_url:
                continue
            base = safe_filename(filename) if filename else safe_filename(title)
            fname = f"{lec_num:02d} - {base}.url"
            fpath = chap_dir / fname
            if fpath.exists() and fpath.stat().st_size > 0:
                continue
            with open(fpath, "w") as f:
                f.write(f"[InternetShortcut]\nURL={ext_url}\n")
            continue

        du = supp.get("download_urls")
        if not du:
            continue
        url = None
        for _k, v in du.items():
            if isinstance(v, list) and v:
                url = v[0].get("file")
                if url:
                    break
        if not url:
            continue
        base = safe_filename(filename) if filename else safe_filename(title)
        fname = f"{lec_num:02d} - {base}"
        ext = os.path.splitext(url)[1]
        if ext and not fname.endswith(ext) and len(fname + ext) < 250:
            fname += ext
        fpath = chap_dir / fname
        if fpath.exists() and fpath.stat().st_size > 0:
            continue
        try:
            download_file(session, url, fpath)
            print(f"    [SUPP] {fpath.name}")
        except Exception as e:
            print(f"    [FAIL] supp {fname}: {e}")