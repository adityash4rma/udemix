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

from .constants import USER_AGENT, MAX_FILENAME_BYTES
from .utils import safe_filename, strip_emojis, collapse_whitespace
from .session import build_session, api_get, paginate
from .course import (extract_slug, resolve_course, fetch_curriculum,
                     parse_curriculum, refresh_lecture_asset)
from .captions import vtt_to_srt, download_captions
from .downloads import (download_file, download_hls_video, pick_best_source,
                        download_video, download_article, download_asset_file,
                        download_supplementary)
from .lectures import process_lecture
from .resources import download_course_resources

__all__ = [
    "USER_AGENT", "MAX_FILENAME_BYTES",
    "safe_filename", "strip_emojis", "collapse_whitespace",
    "build_session", "api_get", "paginate",
    "extract_slug", "resolve_course", "fetch_curriculum",
    "parse_curriculum", "refresh_lecture_asset",
    "vtt_to_srt", "download_captions",
    "download_file", "download_hls_video", "pick_best_source",
    "download_video", "download_article", "download_asset_file",
    "download_supplementary",
    "process_lecture",
    "download_course_resources",
]