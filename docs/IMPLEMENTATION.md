# 页面静态化导出 — 实现说明

## 目标

将任意网页导出为**纯静态、可离线交互**的 HTML 包：

- 内容已渲染在 DOM 中，**不录制、不回放接口请求**
- 图片/CSS/字体等资源下载到同级 `assets/` 目录，HTML 内用相对路径引用
- 通过 DOM diff 补丁记录交互效果，离线页面可点击复现
- 用户自行在 Chrome 中登录，登录完成后手动触发抓取

## 使用方式

### 交互控制面板（推荐）

```bash
cd src
python main.py
# 或
python main.py --ui
```

1. 浏览器访问 `http://127.0.0.1:8765`
2. 输入 URL → 打开页面
3. 在 Chrome 中完成登录并导航到目标页
4. 回到控制面板 → 开始抓取

### CLI 模式

```bash
cd src
python main.py --url "https://example.com/page"
```

程序打开页面后等待你在终端按 Enter，再开始抓取。

## 输出结构

```
output/{host_path}_{timestamp}/
├── index.html          # 入口页面（含 data-export-id 标记）
├── interactions.js     # 交互补丁与事件绑定
├── manifest.json       # 导出元数据
└── assets/
    ├── images/
    ├── css/
    └── fonts/
```

## 核心流程

```
用户确认开始
    ↓
分配 data-export-id → 抓取初始 HTML
    ↓
发现可交互元素（button/a/tab/input 等）
    ↓
对每个元素：reload → 点击 → DOM diff → 记录补丁
    ↓
清理 script/内联事件 → 下载资源 → 注入 interactions.js
    ↓
写入 index.html + manifest.json
```

## 模块说明

| 模块 | 职责 |
|------|------|
| `agent.py` | browser-use 浏览器/LLM 配置（保持不变） |
| `html_capture.py` | DOM 抓取、export-id 分配 |
| `element_explorer.py` | 发现可交互元素、模拟点击 |
| `dom_diff.py` | 两次快照对比，生成最小补丁 |
| `html_sanitizer.py` | 移除 script/内联事件/iframe |
| `resource_downloader.py` | 下载并重写 img/link/css url |
| `interaction_builder.py` | 生成 interactions.js |
| `page_exporter.py` | 主编排 |
| `ui_server.py` | 本地控制面板 |

## 设计决策（已确认）

| 项 | 方案 |
|----|------|
| 交互实现 | DOM diff 补丁（非完整快照） |
| 接口 | 不处理，纯静态，不发请求 |
| URL 输入 | CLI `--url` + 交互控制面板 |
| 探索范围 | 当前页面可见可交互元素 |
| 目标站点 | 任意网站，登录由用户自行完成 |
| 资源策略 | 只保留样式相关资源，去掉 script |

## 已知限制

- 每次交互测试前 reload 页面，复杂多步流程（需先 A 再 B）可能无法覆盖
- 跳转到其他 path 的链接会被跳过
- 动态加载但未渲染到 DOM 的内容不会被捕获
- Canvas/WebGL/Video 流等特殊内容支持有限
