# my-browser-use

基于 [browser-use](https://github.com/browser-use/browser-use) 的网页静态化导出工具。将任意网页导出为可离线交互的纯静态 HTML，图片等资源保存在同级目录。

## 环境要求

- Python 3.11+
- Google Chrome
- `.env` 中配置 LLM（browser-use Agent 基础设施需要）

```env
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.siliconflow.cn/v1
```

## 安装

```bash
pip install browser-use python-dotenv openai aiohttp beautifulsoup4
```

## 使用

### 交互控制面板

```bash
cd src
python main.py
```

打开 `http://127.0.0.1:8765`，输入 URL，在 Chrome 中登录后点击「开始抓取」。

### CLI

```bash
cd src
python main.py --url "https://example.com/page"
```

## 输出

导出结果位于 `src/output/{slug}_{timestamp}/`，用浏览器直接打开 `index.html` 即可离线浏览。

详细设计见 [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)。
