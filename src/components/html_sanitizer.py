from bs4 import BeautifulSoup

REMOVE_TAGS = ('script', 'noscript', 'iframe', 'template')
INLINE_EVENT_ATTRS = (
    'onclick', 'onchange', 'oninput', 'onsubmit', 'onload', 'onerror',
    'onmouseover', 'onmouseout', 'onfocus', 'onblur', 'onkeydown', 'onkeyup',
)


def sanitize_html(html: str) -> str:
    """移除脚本标签、内联事件处理器与危险属性，保留样式和结构。"""
    soup = BeautifulSoup(html, 'html.parser')

    for tag_name in REMOVE_TAGS:
        for node in soup.find_all(tag_name):
            node.decompose()

    for node in soup.find_all(True):
        for attr in INLINE_EVENT_ATTRS:
            if node.has_attr(attr):
                del node[attr]

        for attr in list(node.attrs):
            if attr.startswith('on'):
                del node[attr]

        if node.name == 'a':
            href = node.get('href', '')
            if href.startswith('javascript:'):
                node['href'] = '#'

        if node.name == 'form':
            node['action'] = '#'
            node['method'] = 'get'

    return str(soup)


def inject_interaction_script(html: str) -> str:
    """在 HTML 的 </body> 前注入 interactions.js 引用。"""
    soup = BeautifulSoup(html, 'html.parser')
    if soup.body is None:
        return html

    script = soup.new_tag('script', src='./interactions.js', defer=True)
    soup.body.append(script)
    return str(soup)