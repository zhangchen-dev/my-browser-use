import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import aiohttp
from bs4 import BeautifulSoup

CSS_URL_PATTERN = re.compile(r'url\(\s*[\'"]?([^\'")\s]+)[\'"]?\s*\)')


def _safe_filename(url: str, content_type: str = '') -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name
    if name and '.' in name:
        return re.sub(r'[^\w.\-]', '_', name)[:120]
    ext = '.css' if 'css' in content_type else '.png' if 'image' in content_type else '.bin'
    digest = hashlib.md5(url.encode()).hexdigest()[:12]
    return f'resource_{digest}{ext}'


def _classify_resource(url: str, content_type: str = '') -> str:
    lower = url.lower()
    if 'css' in content_type or lower.endswith('.css'):
        return 'css'
    if any(lower.endswith(ext) for ext in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.ico')):
        return 'images'
    if any(lower.endswith(ext) for ext in ('.woff', '.woff2', '.ttf', '.otf', '.eot')):
        return 'fonts'
    if 'image' in content_type:
        return 'images'
    if 'font' in content_type:
        return 'fonts'
    return 'images'


async def _download_one(session: aiohttp.ClientSession, url: str, dest: Path) -> bool:
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as resp:
            if resp.status != 200:
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(await resp.read())
            return True
    except Exception:
        return False


def _rewrite_css_urls(css_text: str, css_url: str, url_map: dict[str, str]) -> str:
    def repl(match):
        ref = match.group(1)
        if ref.startswith('data:') or ref.startswith('#'):
            return match.group(0)
        absolute = urljoin(css_url, ref)
        local = url_map.get(absolute)
        if local:
            return f'url("{local}")'
        return match.group(0)

    return CSS_URL_PATTERN.sub(repl, css_text)


def _collect_inline_style_urls(style_text: str, page_url: str, url_map: dict[str, str],
                                download_tasks: list[tuple[str, Path, str]], assets_dir: Path):
    for match in CSS_URL_PATTERN.finditer(style_text):
        ref = match.group(1)
        if ref.startswith('data:') or ref.startswith('#'):
            continue
        absolute = urljoin(page_url, ref)
        if absolute not in url_map:
            folder = _classify_resource(absolute)
            filename = _safe_filename(absolute)
            local_rel = f'./assets/{folder}/{filename}'
            url_map[absolute] = local_rel
            download_tasks.append((absolute, assets_dir / folder / filename, ''))


async def download_resources(html: str, page_url: str, assets_dir: Path) -> tuple[str, dict]:
    """下载 HTML 中的静态资源（img / link[stylesheet] / style 块 / 内联 style）并重写为相对路径。"""
    soup = BeautifulSoup(html, 'html.parser')
    url_map: dict[str, str] = {}
    download_tasks: list[tuple[str, Path, str]] = []

    # <img src>、<source src>、<video poster>
    for tag, attr in (('img', 'src'), ('source', 'src'), ('video', 'poster')):
        for node in soup.find_all(tag):
            src = node.get(attr)
            if not src or src.startswith('data:') or src.startswith('blob:'):
                continue
            absolute = urljoin(page_url, src)
            if absolute not in url_map:
                folder = _classify_resource(absolute)
                filename = _safe_filename(absolute)
                local_rel = f'./assets/{folder}/{filename}'
                url_map[absolute] = local_rel
                download_tasks.append((absolute, assets_dir / folder / filename, ''))
            node[attr] = url_map[absolute]

    # <link rel="stylesheet">
    for node in soup.find_all('link', rel=lambda v: v and 'stylesheet' in v):
        href = node.get('href')
        if not href or href.startswith('data:'):
            continue
        absolute = urljoin(page_url, href)
        if absolute not in url_map:
            filename = _safe_filename(absolute, 'css')
            local_rel = f'./assets/css/{filename}'
            url_map[absolute] = local_rel
            download_tasks.append((absolute, assets_dir / 'css' / filename, 'css'))
        node['href'] = url_map[absolute]

    # <style> 块中的 url()
    for node in soup.find_all('style'):
        if node.string:
            _collect_inline_style_urls(node.string, page_url, url_map, download_tasks, assets_dir)

    # 内联 style 属性中的 url()
    for node in soup.find_all(style=True):
        style = node.get('style', '')
        _collect_inline_style_urls(style, page_url, url_map, download_tasks, assets_dir)

    # 下载
    async with aiohttp.ClientSession() as session:
        for remote_url, dest, kind in download_tasks:
            ok = await _download_one(session, remote_url, dest)
            if ok and kind == 'css':
                css_text = dest.read_text(encoding='utf-8', errors='ignore')
                dest.write_text(_rewrite_css_urls(css_text, remote_url, url_map), encoding='utf-8')

    return str(soup), url_map