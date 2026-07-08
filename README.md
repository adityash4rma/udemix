# udemiX

A standalone Python tool that downloads full Udemy courses using `cookies.json` for authentication.
Performs the same job as the [omniget plugin](https://github.com/tonhowtf/omniget-plugin-courses) (actually inspired by it!), plus downloads course-level resources and captions.


## Setup

```sh
pip install -r requirements.txt
```

## Usage

```sh
# Download a specific course
python main.py "https://www.udemy.com/course/reverse-engineering-ghidra/" --cookies cookies.json --output ./my_courses

# Download only chapters 1, 3, 4, and 5
python main.py "https://www.udemy.com/course/course-name/"  --cookies cookies.json -o ./downloads --chapter-filter 1,3-5

# Best quality video (default)
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads

# 720p video
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads --quality 720

# Skip captions
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads --no-captions

# Download all caption languages
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads --caption-locale all

# Skip course-level resources
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads --no-resources

# Full options
python main.py "https://www.udemy.com/course/course-name/" --cookies cookies.json -o ./downloads --quality 1080 --captions --caption-locale en --chapter-filter 2-5
```


## cookies.json Format

The cookies file must contain Udemy session cookies exported as a JSON with at minimum `name` and `value` fields (same format as the
omniGet plugin's `cookies.json`). See `cookies_sample.json` for a template.


## License

Copyright (C) 2026 udemiX contributors

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>. See the
[LICENSE](LICENSE) file for the full text.