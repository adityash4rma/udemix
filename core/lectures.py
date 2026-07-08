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

import json
from pathlib import Path
from typing import Optional

import requests

from .captions import download_captions
from .downloads import (download_article, download_asset_file,
                        download_supplementary, download_video)
from .utils import safe_filename


def process_lecture(session: requests.Session, portal: str, course_id: int,
                    lecture: dict, chap_dir: Path, lec_num: int,
                    target_quality: Optional[int] = None,
                    dl_captions: bool = True, caption_locale: str = "en") -> tuple[int, bool]:
    title = lecture["title"]
    asset = lecture.get("asset") or {}
    lc = lecture.get("lecture_class", "")

    if lc in ("quiz", "practice"):
        fname = f"{lec_num:02d} - {safe_filename(title)} [quiz].json"
        fpath = chap_dir / fname
        if not (fpath.exists() and fpath.stat().st_size > 0) and asset:
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(asset, f, indent=2)
        return 0, False

    atype = (asset.get("asset_type") or "").lower()
    total_bytes = 0
    drm = False

    if atype == "video":
        b, d = download_video(session, portal, course_id, lecture, chap_dir,
                              lec_num, target_quality)
        total_bytes += b
        drm = d
    elif atype == "article":
        download_article(asset, chap_dir, lec_num, title)
    elif atype in ("file", "e-book", "presentation", "audio"):
        total_bytes += download_asset_file(session, asset, chap_dir,
                                           lec_num, title)
    elif atype:
        print(f"    [?] Unknown type '{atype}' for '{title}'")

    if dl_captions:
        tracks = asset.get("captions") or []
        total_bytes += download_captions(session, tracks, chap_dir,
                                         lec_num, title, caption_locale)

    supp = lecture.get("supplementary_assets") or []
    download_supplementary(session, supp, chap_dir, lec_num)

    return total_bytes, drm