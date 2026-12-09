"""Browser automation module re-exported for JARVIS at backend/tools/browser.py."""

from app.tools.builtin.browser_session import browser_manager, PlaywrightBrowserManager
from app.tools.builtin.browser_tools import (
    OpenBrowserTool,
    NavigateTool,
    SearchWebTool,
    ReadPageTool,
    ClickTool,
    TypeTextTool,
    PressKeyTool,
    GetPageTextTool,
    TakeBrowserScreenshotTool,
)

__all__ = [
    "browser_manager",
    "PlaywrightBrowserManager",
    "OpenBrowserTool",
    "NavigateTool",
    "SearchWebTool",
    "ReadPageTool",
    "ClickTool",
    "TypeTextTool",
    "PressKeyTool",
    "GetPageTextTool",
    "TakeBrowserScreenshotTool",
]
