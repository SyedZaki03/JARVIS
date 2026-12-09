from typing import Optional, Dict, Any, Type
from pydantic import BaseModel, Field
from app.tools.base import BaseTool, ToolResult
from app.security.permissions import PermissionLevel, ActionContext
from app.tools.builtin.browser_session import browser_manager


# --- 1. Open Browser Tool ---
class OpenBrowserInput(BaseModel):
    url: Optional[str] = Field(None, description="Optional starting website URL to open (e.g. 'https://google.com')")


class OpenBrowserTool(BaseTool):
    name: str = "open_browser"
    description: str = "Opens or focuses the Playwright web browser session."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = OpenBrowserInput

    async def execute(self, url: Optional[str] = None) -> ToolResult:
        try:
            res = await browser_manager.open_browser(url)
            return ToolResult(
                success=True,
                message=f"Browser opened successfully at: '{res.get('url')}' (Title: '{res.get('title')}')",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to open browser: {str(e)}", error=str(e))


# --- 2. Navigate Tool ---
class NavigateInput(BaseModel):
    url: str = Field(..., description="Target URL to navigate to (e.g. 'https://fastapi.tiangolo.com')")


class NavigateTool(BaseTool):
    name: str = "navigate"
    description: str = "Navigates the browser to the specified URL."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = NavigateInput

    async def execute(self, url: str) -> ToolResult:
        try:
            res = await browser_manager.navigate(url)
            return ToolResult(
                success=True,
                message=f"Navigated to '{res['url']}' (Title: '{res['title']}', Status: {res['status_code']})",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Navigation failed for '{url}': {str(e)}", error=str(e))


# --- 3. Search Web Tool ---
class SearchWebInput(BaseModel):
    query: str = Field(..., description="Search query string (e.g. 'React documentation')")
    engine: str = Field("google", description="Search engine to use: 'google' or 'duckduckgo'")


class SearchWebTool(BaseTool):
    name: str = "search_web"
    description: str = "Searches the web for information using Google or DuckDuckGo."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = SearchWebInput

    async def execute(self, query: str, engine: str = "google") -> ToolResult:
        try:
            res = await browser_manager.search_web(query, engine)
            return ToolResult(
                success=True,
                message=f"Web search completed for '{query}'. Current Page: '{res['title']}' ({res['url']})",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Web search failed: {str(e)}", error=str(e))


# --- 4. Read Page Tool ---
class ReadPageInput(BaseModel):
    pass


class ReadPageTool(BaseTool):
    name: str = "read_page"
    description: str = "Reads and extracts structured text, headings, and key links from the active browser page."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = ReadPageInput

    async def execute(self) -> ToolResult:
        try:
            res = await browser_manager.read_page()
            snippet = res['text_content'][:1000] if res.get('text_content') else "Empty page content"
            return ToolResult(
                success=True,
                message=f"Page read successfully ('{res['title']}'). Content Preview:\n{snippet}",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to read page: {str(e)}", error=str(e))


# --- 5. Click Tool ---
class ClickInput(BaseModel):
    selector: str = Field(..., description="CSS selector or visible text phrase of element to click (e.g. 'button#submit', 'Docs')")


class ClickTool(BaseTool):
    name: str = "click"
    description: str = "Clicks a web element on the active page matching selector or text phrase."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = ClickInput

    def get_action_context(self, arguments: Dict[str, Any]) -> ActionContext:
        selector = str(arguments.get("selector", "")).lower()
        sensitive_keywords = ["submit", "buy", "purchase", "pay", "checkout", "delete", "send", "confirm"]
        requires_confirm = any(kw in selector for kw in sensitive_keywords)

        level = PermissionLevel.CONFIRM_REQUIRED if requires_confirm else PermissionLevel.SAFE
        desc = f"Click browser element '{arguments.get('selector')}'"
        if requires_confirm:
            desc += " (Sensitive Form/Action Button)"

        return ActionContext(
            tool_name=self.name,
            permission_level=level,
            description=desc,
            arguments=arguments
        )

    async def execute(self, selector: str) -> ToolResult:
        try:
            res = await browser_manager.click(selector)
            return ToolResult(
                success=True,
                message=f"Clicked element '{selector}'. Current URL: '{res['url']}'",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Click failed for selector '{selector}': {str(e)}", error=str(e))


# --- 6. Type Text Tool ---
class TypeTextInput(BaseModel):
    selector: str = Field(..., description="CSS selector or input field identifier (e.g. 'textarea[name=\"q\"]', 'Search')")
    text: str = Field(..., description="Text string to type into the input field")


class TypeTextTool(BaseTool):
    name: str = "type"
    description: str = "Types text into a form input field or text area."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = TypeTextInput

    async def execute(self, selector: str, text: str) -> ToolResult:
        try:
            res = await browser_manager.type_text(selector, text)
            return ToolResult(
                success=True,
                message=f"Typed text into field '{selector}'.",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to type into field '{selector}': {str(e)}", error=str(e))


# --- 7. Press Key Tool ---
class PressKeyInput(BaseModel):
    key: str = Field(..., description="Keyboard key to press (e.g. 'Enter', 'Tab', 'Escape', 'ArrowDown')")


class PressKeyTool(BaseTool):
    name: str = "press_key"
    description: str = "Presses a keyboard key on the active browser page."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = PressKeyInput

    async def execute(self, key: str) -> ToolResult:
        try:
            res = await browser_manager.press_key(key)
            return ToolResult(
                success=True,
                message=f"Pressed keyboard key '{key}'.",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to press key '{key}': {str(e)}", error=str(e))


# --- 8. Get Page Text Tool ---
class GetPageTextInput(BaseModel):
    pass


class GetPageTextTool(BaseTool):
    name: str = "get_page_text"
    description: str = "Retrieves raw visible body text content from the active browser page."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = GetPageTextInput

    async def execute(self) -> ToolResult:
        try:
            text = await browser_manager.get_page_text()
            snippet = text[:1500] if text else "No page text found"
            return ToolResult(
                success=True,
                message=f"Extracted page text content ({len(text)} chars). Preview:\n{snippet}",
                data={"text": text}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to extract page text: {str(e)}", error=str(e))


# --- 9. Take Browser Screenshot Tool ---
class TakeBrowserScreenshotInput(BaseModel):
    path: Optional[str] = Field(None, description="Optional target file path to save screenshot PNG image")


class TakeBrowserScreenshotTool(BaseTool):
    name: str = "take_browser_screenshot"
    description: str = "Captures a screenshot PNG image of the current browser page."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = TakeBrowserScreenshotInput

    async def execute(self, path: Optional[str] = None) -> ToolResult:
        try:
            res = await browser_manager.take_browser_screenshot(path)
            return ToolResult(
                success=True,
                message=f"Browser screenshot saved to '{res['filepath']}'. Page: '{res['title']}'",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to capture browser screenshot: {str(e)}", error=str(e))
