import asyncio
import os
import re
import time
from typing import Optional, Dict, Any, List
from pathlib import Path
from app.core.logger import logger

try:
    from playwright.async_api import async_playwright, Playwright, Browser, BrowserContext, Page
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False


class PlaywrightBrowserManager:
    """Manages a persistent, reusable Playwright browser session for JARVIS.
    
    Operates in real-time on Windows, reusing open browser instances and pages
    across multiple automation tasks.
    """

    def __init__(self):
        self._playwright: Optional[Any] = None
        self._browser: Optional[Any] = None
        self._context: Optional[Any] = None
        self._page: Optional[Any] = None
        self._lock = asyncio.Lock()

    async def ensure_page(self) -> Any:
        """Ensures an active Playwright browser page is open and available."""
        if not HAS_PLAYWRIGHT:
            raise RuntimeError("Playwright library is not installed in the python environment.")

        async with self._lock:
            if self._playwright is None:
                logger.info("Initializing Playwright async engine...")
                self._playwright = await async_playwright().start()

            if self._browser is None or not self._browser.is_connected():
                logger.info("Launching Playwright Chromium browser session (headless=False)...")
                self._browser = await self._playwright.chromium.launch(
                    headless=False,
                    args=["--no-sandbox", "--disable-dev-shm-usage"]
                )
                self._context = await self._browser.new_context(
                    viewport={"width": 1280, "height": 800},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
                )
                self._page = await self._context.new_page()
            elif self._page is None or self._page.is_closed():
                if self._context:
                    self._page = await self._context.new_page()
                else:
                    self._context = await self._browser.new_context()
                    self._page = await self._context.new_page()

            return self._page

    async def open_browser(self, url: Optional[str] = None) -> Dict[str, Any]:
        """Opens or focuses the browser session, navigating to an optional starting URL."""
        page = await self.ensure_page()
        if url and str(url).strip():
            raw_url = str(url).strip()
            if raw_url.lower() in ("chrome", "browser", "google chrome", "chromium", "default", "none"):
                target_url = "https://www.google.com"
            elif raw_url.startswith("http://") or raw_url.startswith("https://"):
                target_url = raw_url
            elif "." in raw_url and " " not in raw_url:
                target_url = "https://" + raw_url
            else:
                clean_slug = re.sub(r"[^a-zA-Z0-9]", "", raw_url).lower()
                target_url = f"https://www.{clean_slug}.com" if clean_slug else f"https://www.google.com/search?q={raw_url.replace(' ', '+')}"

            logger.info(f"Opening browser at URL: {target_url}")
            try:
                await page.goto(target_url, wait_until="commit", timeout=30000)
            except Exception as e:
                logger.warning(f"Browser navigation notice for '{target_url}': {str(e)}. Retrying fallback search...")
                search_url = f"https://www.google.com/search?q={raw_url.replace(' ', '+')}"
                try:
                    await page.goto(search_url, wait_until="commit", timeout=30000)
                except Exception:
                    pass

        title = await page.title()
        current_url = page.url
        return {
            "status": "browser_open",
            "url": current_url,
            "title": title
        }

    async def navigate(self, url: str) -> Dict[str, Any]:
        """Navigates current active page to target URL."""
        raw_url = str(url).strip()
        if raw_url.lower() in ("chrome", "browser", "google chrome", "chromium", "default"):
            target_url = "https://www.google.com"
        elif raw_url.startswith("http://") or raw_url.startswith("https://"):
            target_url = raw_url
        elif "." in raw_url and " " not in raw_url:
            target_url = "https://" + raw_url
        else:
            clean_slug = re.sub(r"[^a-zA-Z0-9]", "", raw_url).lower()
            target_url = f"https://www.{clean_slug}.com" if clean_slug else f"https://www.google.com/search?q={raw_url.replace(' ', '+')}"

        page = await self.ensure_page()
        logger.info(f"Navigating Playwright browser to: {target_url}")
        status_code = 200
        try:
            response = await page.goto(target_url, wait_until="commit", timeout=30000)
            status_code = response.status if response else 200
        except Exception as e:
            logger.warning(f"Navigation notice for '{target_url}': {str(e)}")

        title = await page.title()
        return {
            "url": page.url,
            "title": title,
            "status_code": status_code
        }



    async def search_web(self, query: str, engine: str = "google") -> Dict[str, Any]:
        """Performs a web search for the specified query."""
        page = await self.ensure_page()
        encoded_query = query.replace(" ", "+")
        
        if engine.lower() == "duckduckgo":
            search_url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        else:
            search_url = f"https://www.google.com/search?q={encoded_query}"

        logger.info(f"Performing web search: '{query}' via {engine} ({search_url})")
        await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        
        title = await page.title()
        text_content = await self.get_page_text()
        snippet = text_content[:1500] if text_content else "No text extracted"
        
        return {
            "query": query,
            "engine": engine,
            "url": page.url,
            "title": title,
            "content_snippet": snippet
        }

    async def read_page(self) -> Dict[str, Any]:
        """Extracts clean structured text, headings, and links from current page."""
        page = await self.ensure_page()
        title = await page.title()
        url = page.url
        
        text = await page.evaluate("""() => {
            const body = document.querySelector('body');
            return body ? body.innerText : '';
        }""")
        
        headings = await page.evaluate("""() => {
            const elements = Array.from(document.querySelectorAll('h1, h2, h3'));
            return elements.map(e => e.innerText.trim()).filter(t => t.length > 0).slice(0, 15);
        }""")

        links = await page.evaluate("""() => {
            const elements = Array.from(document.querySelectorAll('a[href]'));
            return elements.map(e => ({
                text: e.innerText.trim(),
                href: e.href
            })).filter(l => l.text.length > 0 && l.href.startsWith('http')).slice(0, 20);
        }""")

        return {
            "url": url,
            "title": title,
            "headings": headings,
            "links_sample": links,
            "text_content": text[:3000] if text else ""
        }

    async def get_page_text(self) -> str:
        """Returns body inner text content of the active page."""
        page = await self.ensure_page()
        try:
            return await page.evaluate("() => document.body ? document.body.innerText : ''")
        except Exception as e:
            logger.warning(f"Error fetching page text: {str(e)}")
            return ""

    async def click(self, selector: str) -> Dict[str, Any]:
        """Clicks an element matching CSS selector or text phrase."""
        page = await self.ensure_page()
        logger.info(f"Clicking element: '{selector}'")
        
        # Try clicking by exact/css selector first, then by text if selector fails
        try:
            await page.click(selector, timeout=5000)
        except Exception:
            # Fallback to text selector
            text_selector = f"text={selector}"
            await page.click(text_selector, timeout=5000)

        # Wait briefly for potential page reaction/navigation
        await asyncio.sleep(1.0)
        
        return {
            "action": "click",
            "selector": selector,
            "url": page.url,
            "title": await page.title()
        }

    async def type_text(self, selector: str, text: str) -> Dict[str, Any]:
        """Types text into an input field matching selector."""
        page = await self.ensure_page()
        logger.info(f"Typing into '{selector}': '{text}'")
        
        try:
            await page.fill(selector, text, timeout=5000)
        except Exception:
            text_selector = f"text={selector}"
            await page.fill(text_selector, text, timeout=5000)

        return {
            "action": "type",
            "selector": selector,
            "text_length": len(text),
            "url": page.url
        }

    async def press_key(self, key: str) -> Dict[str, Any]:
        """Presses a keyboard key on the active page (e.g. Enter, Tab, Escape)."""
        page = await self.ensure_page()
        logger.info(f"Pressing keyboard key: '{key}'")
        await page.keyboard.press(key)
        await asyncio.sleep(0.5)
        return {
            "action": "press_key",
            "key": key,
            "url": page.url
        }

    async def take_browser_screenshot(self, path: Optional[str] = None) -> Dict[str, Any]:
        """Captures a screenshot of the active browser window."""
        page = await self.ensure_page()
        
        if not path:
            screenshots_dir = Path("screenshots")
            screenshots_dir.mkdir(exist_ok=True)
            timestamp = int(time.time())
            path = str(screenshots_dir / f"browser_screenshot_{timestamp}.png")

        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        await page.screenshot(path=path, full_page=False)
        logger.info(f"Browser screenshot captured to: {path}")

        return {
            "status": "screenshot_taken",
            "filepath": os.path.abspath(path),
            "url": page.url,
            "title": await page.title()
        }

    async def close(self) -> None:
        """Closes browser session and cleanup Playwright engine."""
        async with self._lock:
            if self._page and not self._page.is_closed():
                await self._page.close()
                self._page = None
            if self._context:
                await self._context.close()
                self._context = None
            if self._browser:
                await self._browser.close()
                self._browser = None
            if self._playwright:
                await self._playwright.stop()
                self._playwright = None
            logger.info("Playwright browser session closed.")


browser_manager = PlaywrightBrowserManager()
