import json
from urllib.parse import urlparse

ASSIGN_EXPORT_IDS_JS = """() => {
    let id = 0;
    document.body.querySelectorAll('*').forEach(el => {
        if (!el.hasAttribute('data-export-id')) {
            el.setAttribute('data-export-id', String(id++));
        }
    });
    return String(id);
}"""

CAPTURE_SNAPSHOT_JS = """() => {
    const nodes = {};
    document.body.querySelectorAll('[data-export-id]').forEach(el => {
        const attrs = {};
        for (const attr of el.attributes) {
            if (attr.name === 'data-export-id') continue;
            attrs[attr.name] = attr.value;
        }
        nodes[el.getAttribute('data-export-id')] = {
            tag: el.tagName.toLowerCase(),
            attrs,
            classList: [...el.classList],
            innerHTML: el.innerHTML,
        };
    });
    return JSON.stringify(nodes);
}"""

GET_OUTER_HTML_JS = """() => document.documentElement.outerHTML"""

GET_PAGE_INFO_JS = """() => JSON.stringify({
    url: window.location.href,
    title: document.title
})"""


async def assign_export_ids(page) -> int:
    """为页面所有元素分配 data-export-id 属性，返回分配数量。"""
    result = await page.evaluate(ASSIGN_EXPORT_IDS_JS)
    return int(result or 0)


async def capture_snapshot(page) -> dict:
    """抓取当前 DOM 快照（基于 data-export-id 的结构化数据）。"""
    raw = await page.evaluate(CAPTURE_SNAPSHOT_JS)
    return json.loads(raw) if raw else {}


async def capture_html(page) -> str:
    """获取当前页面的完整 outerHTML。"""
    return await page.evaluate(GET_OUTER_HTML_JS)


async def get_page_info(page) -> dict:
    """获取当前页面的 url 和 title。"""
    raw = await page.evaluate(GET_PAGE_INFO_JS)
    return json.loads(raw) if raw else {'url': '', 'title': ''}


def slug_from_url(url: str) -> str:
    """从 URL 生成安全的目录名。"""
    parsed = urlparse(url)
    host = parsed.netloc.replace(':', '_')
    path = parsed.path.strip('/').replace('/', '_') or 'index'
    return f'{host}_{path}'[:80]