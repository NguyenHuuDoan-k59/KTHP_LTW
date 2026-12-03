import os
import re
import mimetypes
import requests
from urllib.parse import urlparse
from pathlib import Path

README = Path("README.md")
IMAGE_DIR = Path("images")
IMAGE_DIR.mkdir(exist_ok=True)

content = README.read_text(encoding="utf-8")
session = requests.Session()
image_count = 0
cache = {}

def download_image(url):
    global image_count

    if url in cache:
        return cache[url]

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        mime = response.headers.get("Content-Type", "").split(";")[0]

        if not mime.startswith("image/"):
            print("Không phải ảnh:", url)
            return None

        ext = mimetypes.guess_extension(mime) or ".png"

        image_count += 1
        filename = f"image_{image_count:03d}{ext}"

        (IMAGE_DIR / filename).write_bytes(response.content)

        cache[url] = filename
        print("Đã tải:", filename)

        return filename

    except Exception as e:
        print("Lỗi tải ảnh:", url, e)
        return None

# Xử lý ảnh HTML: <img src="...">
def replace_html(match):
    prefix, quote, url, suffix = match.groups()

    filename = download_image(url)

    if filename:
        return prefix + quote + "images/" + filename + quote + suffix

    return match.group(0)

content = re.sub(
    r'(<img\b[^>]*?\bsrc\s*=\s*)(["\'])(https?://[^"\']+)\2([^>]*>)',
    replace_html,
    content,
    flags=re.IGNORECASE
)

# Xử lý ảnh Markdown: ![alt](url)
def replace_markdown(match):
    alt, url = match.groups()

    filename = download_image(url)

    if filename:
        return f"![{alt}](images/{filename})"

    return match.group(0)

content = re.sub(
    r'!\[([^\]]*)\]\((https?://[^)\s]+)\)',
    replace_markdown,
    content
)

README.write_text(content, encoding="utf-8")

print("\nHOÀN THÀNH!")
print("Tổng số ảnh đã tải:", image_count)
print("Thư mục ảnh:", IMAGE_DIR.resolve())