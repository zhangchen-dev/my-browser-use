import asyncio
import os
import subprocess
from pathlib import Path

from browser_use import Browser, ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

PROJECT_DIR = Path(os.path.dirname(os.path.abspath(__file__))).parent
OUTPUT_DIR = PROJECT_DIR / 'output'
OUTPUT_DIR.mkdir(exist_ok=True)

_BROWSER: Browser | None = None


def create_llm() -> ChatOpenAI:
    """创建 LLM 实例，用于 browser-use Agent 推理。"""
    return ChatOpenAI(model='Qwen/Qwen3.5-397B-A17B')


def _get_chrome_user_data_dir() -> str | None:
    """获取本地 Chrome 用户数据目录路径。"""
    try:
        result = subprocess.run(
            ['powershell', '-Command', 'Write-Host $env:LOCALAPPDATA\\Google\\Chrome\\User Data'],
            capture_output=True, text=True, shell=True,
        )
        path = result.stdout.strip()
        return path if path else None
    except Exception:
        return None


def _close_existing_chrome():
    """关闭已有 Chrome 进程以避免冲突。"""
    try:
        subprocess.run(
            ['taskkill', '/f', '/im', 'chrome.exe'],
            capture_output=True, text=True, shell=True,
        )
    except Exception:
        pass


async def create_browser() -> Browser:
    """创建并启动 browser-use 浏览器实例（单例）。"""
    global _BROWSER
    if _BROWSER is not None:
        return _BROWSER

    _close_existing_chrome()
    user_data_dir = _get_chrome_user_data_dir()

    kwargs: dict = dict(
        channel='chrome',
        enable_default_extensions=False,
        headless=False,
        window_size=(1440, 1000),
    )
    if user_data_dir:
        kwargs['user_data_dir'] = user_data_dir

    _BROWSER = Browser(**kwargs)
    await _BROWSER.start()
    return _BROWSER


async def close_browser():
    """关闭浏览器实例。"""
    global _BROWSER
    if _BROWSER is not None:
        await _BROWSER.kill()
        _BROWSER = None