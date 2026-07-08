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

import argparse
import os
import re
import sys
from pathlib import Path

from core import (build_session, download_course_resources, extract_slug,
                  fetch_curriculum, parse_curriculum, process_lecture,
                  resolve_course, safe_filename)


def main():
    parser = argparse.ArgumentParser(description="Download a Udemy course")
    parser.add_argument("course_url", help="Full Udemy course URL")
    parser.add_argument("--cookies", "-c",
                        default=os.path.join(os.path.dirname(__file__), "..", "cookies.json"),
                        help="Path to cookies.json")
    parser.add_argument("--output", "-o", default=".", help="Output directory")
    parser.add_argument("--quality", "-q", default=None,
                        help="Target video quality (e.g. 720, 1080, best)")
    parser.add_argument("--captions", default=True, action=argparse.BooleanOptionalAction,
                        help="Download captions (default: True)")
    parser.add_argument("--caption-locale", default="en",
                        help="Caption locale (en, all, etc)")
    parser.add_argument("--no-resources", action="store_true",
                        help="Skip course-level resources")
    parser.add_argument("--chapter-filter", default=None,
                        help="Comma/range filter (e.g. 1,3-5)")
    args = parser.parse_args()

    cookies_path = Path(args.cookies)
    if not cookies_path.exists():
        print(f"[!] Cookies file not found: {cookies_path}", file=sys.stderr)
        sys.exit(1)

    print("[*] Building authenticated session...")
    session, portal, csrf = build_session(str(cookies_path))
    print(f"[*] Portal: {portal}.udemy.com")

    slug = extract_slug(args.course_url)
    print(f"[*] Course slug: {slug}")

    print("[*] Resolving course ID...")
    course_id, course_title, course_locale = resolve_course(session, slug, portal)
    print(f"[*] ID={course_id}, Title={course_title}")

    target_q = None
    if args.quality and args.quality.lower() != "best":
        digits = re.sub(r"\D", "", args.quality)
        if digits:
            target_q = int(digits)

    print("[*] Fetching curriculum...")
    items = fetch_curriculum(session, portal, course_id)
    chapters = parse_curriculum(items)
    total_lectures = sum(1 for ch in chapters for lec in ch["lectures"])
    print(f"[*] {len(chapters)} chapters, {total_lectures} items")

    chapter_filter: set = set()
    if args.chapter_filter:
        for part in args.chapter_filter.split(","):
            part = part.strip()
            if "-" in part:
                a, b = part.split("-", 1)
                for n in range(int(a.strip()), int(b.strip()) + 1):
                    chapter_filter.add(n)
            elif part:
                chapter_filter.add(int(part))

    course_dir = Path(args.output) / safe_filename(course_title)
    course_dir.mkdir(parents=True, exist_ok=True)

    completed = 0
    total_bytes = 0
    drm_count = 0

    for ch_idx, chapter in enumerate(chapters):
        ch_num = ch_idx + 1
        if chapter_filter and ch_num not in chapter_filter:
            continue

        ch_name = f"{ch_num:02d} - {safe_filename(chapter['title'])}"
        ch_dir = course_dir / ch_name
        ch_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n[CHAPTER {ch_num}/{len(chapters)}] {chapter['title']}")

        for lec_idx, lecture in enumerate(chapter["lectures"]):
            lec_num = lec_idx + 1
            pct = (completed / max(total_lectures, 1)) * 100
            label = f"[{pct:5.1f}% L{lec_num}] {lecture['title']}"
            print(f"  {label}")

            b, d = process_lecture(
                session, portal, course_id, lecture, ch_dir, lec_num,
                target_q, args.captions, args.caption_locale,
            )
            total_bytes += b
            drm_count += d
            if lecture.get("lecture_class") == "lecture":
                completed += 1

    if not args.no_resources:
        print(f"\n[RESOURCES]")
        download_course_resources(session, portal, course_id, course_dir)

    print(f"\n[DONE] {completed} lectures, {total_bytes:,} bytes, {drm_count} DRM-skipped")
    print(f"       Output: {course_dir}")


if __name__ == "__main__":
    main()