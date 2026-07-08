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
from pathlib import Path

import requests

from .session import api_get
from .utils import safe_filename


def download_course_resources(session: requests.Session, portal: str,
                              course_id: int, course_dir: Path) -> int:
    """Download course-level resources (not per-lecture supplementary assets)."""
    url = f"https://{portal}.udemy.com/api-2.0/courses/{course_id}/resources/"
    try:
        r = api_get(session, url)
    except Exception as e:
        print(f"  [RESOURCES] No resource endpoint: {e}")
        return 0

    data = r.json()
    results = data.get("results", [])
    if not results:
        print("  [RESOURCES] None found")
        return 0

    res_dir = course_dir / "00 - Course Resources"
    res_dir.mkdir(parents=True, exist_ok=True)
    total = 0

    for i, res in enumerate(results, 1):
        title = res.get("title", "")
        filename = res.get("filename", "")
        du = res.get("download_urls") or {}
        url = None
        if isinstance(du, dict):
            for k in sorted(du.keys(), reverse=True):
                v = du[k]
                if isinstance(v, list) and v:
                    url = v[0].get("file")
                    if url:
                        break

        if not url:
            ext_url = res.get("url") or res.get("external_url") or ""
            if ext_url:
                base = safe_filename(title or filename or f"resource_{i}")
                fname = f"{i:02d} - {base}.url"
                fpath = res_dir / fname
                if not (fpath.exists() and fpath.stat().st_size > 0):
                    with open(fpath, "w") as f:
                        f.write(f"[InternetShortcut]\nURL={ext_url}\n")
                print(f"  [RESOURCE] {fname} (link)")
            continue

        base = safe_filename(filename) if filename else safe_filename(title or f"resource_{i}")
        fname = f"{i:02d} - {base}"
        ext = os.path.splitext(url)[1]
        if ext and not fname.endswith(ext) and len(fname + ext) < 250:
            fname += ext
        fpath = res_dir / fname
        if fpath.exists() and fpath.stat().st_size > 0:
            total += fpath.stat().st_size
            continue
        try:
            from .downloads import download_file
            sz = download_file(session, url, fpath)
            total += sz
            print(f"  [RESOURCE] {fpath.name} ({sz} bytes)")
        except Exception as e:
            print(f"  [FAIL] resource {fname}: {e}")

    return total