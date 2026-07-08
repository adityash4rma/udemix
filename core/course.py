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
import re
import sys
from typing import Optional

import requests

from .session import api_get, paginate


def extract_slug(url: str) -> str:
    m = re.search(r"/course/([a-zA-Z0-9_-]+)", url)
    if not m:
        raise ValueError(f"Cannot parse course URL: {url}")
    return m.group(1)


def resolve_course(session: requests.Session, slug: str, portal: str) -> tuple[int, str, Optional[str]]:
    """Resolve course ID and title from the course page HTML."""
    url = f"https://{portal}.udemy.com/course/{slug}/"
    r = session.get(url)
    r.raise_for_status()

    cid = None
    pats = [
        r'data-clp-course-id="(\d+)"',
        r'data-course-id="(\d+)"',
        r'courseId[=:](\d+)',
        r'&?quot;courseId&?quot;\s*:\s*(\d+)',
        r'"courseId"\s*:\s*"?(\d+)"?',
        r'"id"\s*:\s*(\d+)\s*,\s*"title"',
    ]
    for pat in pats:
        text_clean = r.text.replace("&quot;", '"')
        m = re.search(pat, text_clean) or re.search(pat, r.text)
        if m:
            cid = int(m.group(1))
            break

    if not cid:
        raise ValueError("Could not resolve course ID from HTML. Session may be invalid.")

    title = slug
    tm = re.search(r"<title>(.+?)</title>", r.text, re.DOTALL)
    if tm:
        title = html_mod.unescape(tm.group(1).strip())
        title = re.sub(r"\s*[|–-]\s*Udemy$", "", title).strip()

    locale = None
    lm = re.search(r'"locale"\s*:\s*"([a-z]{2}_[A-Z]{2})"', r.text)
    if lm:
        locale = lm.group(1)

    return cid, title, locale


def fetch_curriculum(session: requests.Session, portal: str, course_id: int) -> list:
    url = f"https://{portal}.udemy.com/api-2.0/courses/{course_id}/subscriber-curriculum-items/"
    params = {
        "fields[lecture]": "title,object_index,asset,supplementary_assets",
        "fields[chapter]": "title,object_index",
        "fields[quiz]": "title,object_index,type",
        "fields[practice]": "title,object_index",
        "fields[asset]": "title,filename,asset_type,status,is_external,media_license_token,course_is_drmed,media_sources,captions,stream_urls,download_urls,external_url,body",
        "page_size": "200",
    }
    return paginate(session, url, params)


def parse_curriculum(items: list) -> list:
    chapters = []
    current = None
    for item in items:
        cls = item.get("_class", "")
        if cls == "chapter":
            if current:
                chapters.append(current)
            current = {
                "id": item.get("id", 0),
                "title": item.get("title", ""),
                "object_index": item.get("object_index", 0),
                "lectures": [],
            }
        elif cls in ("lecture", "quiz", "practice"):
            if current is None:
                current = {"id": 0, "title": "Introduction", "object_index": 0, "lectures": []}
            current["lectures"].append({
                "id": item.get("id", 0),
                "title": item.get("title", ""),
                "object_index": item.get("object_index", 0),
                "lecture_class": cls,
                "asset": item.get("asset"),
                "supplementary_assets": item.get("supplementary_assets"),
            })
    if current:
        chapters.append(current)
    return chapters


def refresh_lecture_asset(session: requests.Session, portal: str,
                         course_id: int, lecture_id: int) -> Optional[dict]:
    url = f"https://{portal}.udemy.com/api-2.0/users/me/subscribed-courses/{course_id}/lectures/{lecture_id}/"
    params = {
        "fields[lecture]": "asset",
        "fields[asset]": "title,filename,asset_type,status,media_license_token,course_is_drmed,media_sources,stream_urls,download_urls,captions",
    }
    try:
        r = api_get(session, url, params)
        return r.json().get("asset")
    except Exception as e:
        print(f"    [WARN] refresh failed: {e}", file=sys.stderr)
        return None