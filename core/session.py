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
import re
import time

import requests

from .constants import USER_AGENT


def build_session(cookies_path: str) -> tuple[requests.Session, str, str]:
    """Build a requests Session with Udemy cookies. Returns (session, portal, csrf_token)."""
    with open(cookies_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    cookies = raw if isinstance(raw, list) else raw.get("cookies", [])

    s = requests.Session()
    s.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/plain, */*",
        "X-Requested-With": "XMLHttpRequest",
        "accept-language": "en_US",
    })

    portal = "www"
    csrf = ""
    for c in cookies:
        name = c.get("name", "")
        value = c.get("value", "")
        domain = c.get("domain", ".udemy.com")
        path = c.get("path", "/")
        s.cookies.set(name, value, domain=domain, path=path)
        if name == "csrftoken":
            csrf = value.strip('"')
        m = re.match(r"\.?(.+)\.udemy\.com$", domain)
        if m and m.group(1) != "www":
            portal = m.group(1)

    if csrf:
        s.headers["X-CSRFToken"] = csrf
    s.headers["Origin"] = f"https://{portal}.udemy.com"
    s.headers["Referer"] = f"https://{portal}.udemy.com/"

    return s, portal, csrf


def api_get(session: requests.Session, url: str, params: dict = None, retries: int = 3) -> requests.Response:
    for attempt in range(retries):
        r = session.get(url, params=params)
        if r.status_code == 200:
            return r
        if r.status_code in (401, 403):
            if r.status_code == 403 and "cf-browser-verification" in r.text:
                if attempt < retries - 1:
                    time.sleep(1 * (2 ** attempt))
                    continue
            raise RuntimeError(f"API error ({r.status_code}): {r.text[:300]}")
        if attempt < retries - 1:
            time.sleep(0.5 * (2 ** attempt))
        else:
            raise RuntimeError(f"API error ({r.status_code}): {r.text[:300]}")


def paginate(session: requests.Session, url: str, params: dict = None) -> list:
    all_results = []
    while url:
        r = api_get(session, url, params)
        data = r.json()
        params = None
        all_results.extend(data.get("results", []))
        url = data.get("next") or None
        if url:
            time.sleep(0.2)
    return all_results