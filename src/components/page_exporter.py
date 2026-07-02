import asyncio
import datetime
import json
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from components.dom_diff import compute_diff, has_visible_changes
from components.element_explorer import (
    click_element,
    discover_interactive_elements,
    get_current_url,
    wait_for_settle,
)
from components.html_capture import (
    assign_export_ids,
    capture_html,
    capture_snapshot,
    get_page_info,
    slug_from_url,
)
from components.html_sanitizer import inject_interaction_script, sanitize_html
from components.interaction_builder import write_interactions_js
from components.resource_downloader import download_resources


def _same_page(url1: str, url2: str) -> bool:
    """判断两个 URL 是否为同一页面（忽略 hash 和 query）。"""
    p1, p2 = urlparse(url1), urlparse(url2)
    return p1.scheme == p2.scheme and p1.netloc == p2.netloc and p1.path == p2.path


@dataclass
class ExportResult:
    success: bool
    output_dir: Path | None = None
    source_url: str = ''
    interactions_count: int = 0
    message: str = ''
    errors: list[str] = field(default_factory=list)


async def export_current_page(
    browser,
    output_root: Path,
    max_elements: int = 80,
    on_progress=None,
) -> ExportResult:
    """导出当前浏览器页面为可离线交互的静态 HTML 包。

    流程：
        1. 分配 data-export-id → 抓取初始 HTML
        2. 发现可交互元素
        3. 对每个元素：reload → 点击 → DOM diff → 记录补丁
        4. 清理 HTML → 下载资源 → 注入 interactions.js
        5. 写入 index.html + manifest.json
    """
    errors: list[str] = []
    page = await browser.must_get_current_page()
    page_info = await get_page_info(page)
    source_url = page_info.get('url') or await get_current_url(page)

    if not source_url or source_url.startswith('about:'):
        return ExportResult(success=False, message='当前浏览器页面无效，请先打开目标页面', errors=errors)

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    slug = slug_from_url(source_url)
    output_dir = output_root / f'{slug}_{timestamp}'
    assets_dir = output_dir / 'assets'
    output_dir.mkdir(parents=True, exist_ok=True)

    def report(msg: str):
        print(msg)
        if on_progress:
            on_progress(msg)

    report(f'📄 开始导出: {source_url}')

    # 1. 抓取初始 HTML
    await assign_export_ids(page)
    raw_html = await capture_html(page)

    # 2. 发现可交互元素
    elements = await discover_interactive_elements(page)
    report(f'🔍 发现 {len(elements)} 个可交互元素')

    # 3. 逐个测试交互
    interactions: list[dict] = []
    total = min(len(elements), max_elements)

    for idx, item in enumerate(elements[:max_elements]):
        selector = item['selector']
        label = item.get('text') or item.get('tag') or selector
        report(f'  [{idx + 1}/{total}] 测试: {label}')

        try:
            await page.goto(source_url)
            await wait_for_settle(page, 1.0)
            await assign_export_ids(page)
            before = await capture_snapshot(page)

            clicked = await click_element(page, selector)
            if not clicked:
                continue

            await wait_for_settle(page, 0.8)
            after_url = await get_current_url(page)
            if not _same_page(after_url, source_url):
                report(f'    ↪ 跳过（发生页面跳转）')
                continue

            after = await capture_snapshot(page)
            patch = compute_diff(before, after)
            if not has_visible_changes(patch):
                continue

            interactions.append({
                'trigger': selector,
                'description': label,
                'patch': patch,
            })
            report(f'    ✓ 记录交互补丁 ({len(patch)} 处变更)')
        except Exception as exc:
            errors.append(f'{selector}: {exc}')
            report(f'    ✗ 失败: {exc}')

    # 4. 清理 HTML 并下载资源
    report('🧹 清理 HTML 并下载资源...')
    cleaned_html = sanitize_html(raw_html)
    final_html, resource_map = await download_resources(cleaned_html, source_url, assets_dir)
    final_html = inject_interaction_script(final_html)

    # 5. 写入文件
    (output_dir / 'index.html').write_text(final_html, encoding='utf-8')
    write_interactions_js(output_dir, interactions)

    manifest = {
        'source_url': source_url,
        'title': page_info.get('title', ''),
        'exported_at': timestamp,
        'interactions_count': len(interactions),
        'resources_count': len(resource_map),
        'interactions': [
            {'trigger': i['trigger'], 'description': i['description'], 'patch_count': len(i['patch'])}
            for i in interactions
        ],
    }
    (output_dir / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    report(f'✅ 导出完成: {output_dir}')
    return ExportResult(
        success=True,
        output_dir=output_dir,
        source_url=source_url,
        interactions_count=len(interactions),
        message=f'已导出到 {output_dir}',
        errors=errors,
    )


async def open_page(browser, url: str):
    """在浏览器中打开指定 URL。"""
    page = await browser.must_get_current_page()
    await page.goto(url)
    await asyncio.sleep(1.5)