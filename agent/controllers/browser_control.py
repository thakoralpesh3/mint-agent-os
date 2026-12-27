#!/usr/bin/env python3
"""
Browser Controller for MintPilot on Linux Mint
Enables deep browser automation through:
1. Obscura headless browser engine (Rust/V8, CDP & MCP, low RAM, zero Chromium overhead)
2. Native desktop GUI controls (Firefox, Chrome, Chromium, Brave)
3. Direct lightweight HTTP fallback when Obscura is unavailable
"""

import json
import os
import re
import time
import shutil
import tempfile
import threading
import urllib.request
import urllib.parse
import subprocess
from typing import Dict, Any, List, Optional

from agent.controllers.gui_control import GUIController

_OBSCURA_CANDIDATES = (
    "/usr/local/bin/obscura",
    "/opt/obscura/obscura",
    os.path.expanduser("~/.local/bin/obscura"),
)

_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_LINK_RE = re.compile(r'<a[^>]+href=["\'](https?://[^"\']+)["\'][^>]*>(.*?)</a>', re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


class BrowserController:
    """Automates and controls web browsers (Obscura headless + desktop browsers) on Linux Mint."""

    SUPPORTED_BROWSERS = ["firefox", "google-chrome", "chromium-browser", "brave-browser"]

    def __init__(self, gui_controller: Optional[GUIController] = None):
        self.gui = gui_controller or GUIController()
        self.active_browser = self._detect_default_browser()
        self.obscura_bin = self._find_obscura()
        self._obscura_version: Optional[str] = None
        self._obscura_version_bin: Optional[str] = None
        self._cdp_proc: Optional[subprocess.Popen] = None
        self._cdp_port: Optional[int] = None
        self._cdp_lock = threading.Lock()

    def _detect_default_browser(self) -> str:
        """Finds the primary installed desktop browser on the system."""
        for b in self.SUPPORTED_BROWSERS:
            if shutil.which(b):
                return b
        return "firefox"

    def _find_obscura(self) -> Optional[str]:
        found = shutil.which("obscura")
        if found:
            return found
        for path in _OBSCURA_CANDIDATES:
            if os.path.isfile(path) and os.access(path, os.X_OK):
                return path
        return None

    # ==================== OBSCURA AGENT BROWSER ENGINE ====================

    def get_obscura_status(self) -> Dict[str, Any]:
        """Returns Obscura installation and CDP server status (version cached per binary path)."""
        self.obscura_bin = self.obscura_bin or self._find_obscura()
        if not self.obscura_bin:
            return {
                "installed": False,
                "binary_path": None,
                "version": None,
                "cdp_running": False,
                "cdp_url": None,
                "install_hint": "Run ./scripts/install_obscura.sh to install Obscura browser.",
            }
        if self._obscura_version_bin != self.obscura_bin:
            version = None
            try:
                proc = subprocess.run(
                    [self.obscura_bin, "--version"],
                    capture_output=True, text=True, timeout=5
                )
                if proc.returncode == 0:
                    version = proc.stdout.strip() or proc.stderr.strip()
            except Exception:
                pass
            self._obscura_version = version
            self._obscura_version_bin = self.obscura_bin
        with self._cdp_lock:
            cdp_running = self._cdp_proc is not None and self._cdp_proc.poll() is None
            port = self._cdp_port if cdp_running else None
        return {
            "installed": True,
            "binary_path": self.obscura_bin,
            "version": self._obscura_version,
            "cdp_running": cdp_running,
            "cdp_url": f"ws://127.0.0.1:{port}/devtools/browser" if port else None,
        }

    def fetch_with_obscura(
        self,
        url: str,
        dump: str = "markdown",
        eval_js: Optional[str] = None,
        screenshot_path: Optional[str] = None,
        timeout: int = 15,
        wait_until: Optional[str] = None,
        allow_private_network: bool = False,
        stealth: bool = False,
    ) -> Dict[str, Any]:
        """Fetches/renders a URL using Obscura's Rust/V8 engine (no Chromium required)."""
        self.obscura_bin = self.obscura_bin or self._find_obscura()
        if not self.obscura_bin:
            return {"status": "failed", "error": "Obscura browser is not installed."}

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        cmd = [self.obscura_bin]
        if stealth:
            cmd.append("--stealth")
        cmd.extend(["fetch", url, "--timeout", str(int(timeout))])
        if allow_private_network:
            cmd.append("--allow-private-network")
        if wait_until:
            cmd.extend(["--wait-until", wait_until])
        if eval_js:
            cmd.extend(["--eval", eval_js])
        elif screenshot_path:
            cmd.extend(["--screenshot", screenshot_path])
        else:
            cmd.extend(["--dump", dump])

        start_t = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=max(int(timeout) + 10, 20),
            )
            elapsed_ms = round((time.monotonic() - start_t) * 1000, 1)
            if proc.returncode != 0:
                return {
                    "status": "failed",
                    "engine": "obscura",
                    "url": url,
                    "latency_ms": elapsed_ms,
                    "error": (proc.stderr or proc.stdout).strip()[:500],
                }
            result: Dict[str, Any] = {
                "status": "success",
                "engine": "obscura",
                "url": url,
                "latency_ms": elapsed_ms,
            }
            if screenshot_path:
                result["screenshot_path"] = screenshot_path
                result["size_bytes"] = os.path.getsize(screenshot_path) if os.path.exists(screenshot_path) else 0
            else:
                result["content"] = proc.stdout.strip()
            return result
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "engine": "obscura", "url": url, "error": f"Timed out after {timeout}s"}
        except Exception as e:
            return {"status": "failed", "engine": "obscura", "url": url, "error": str(e)}

    def scrape_with_obscura(
        self,
        urls: List[str],
        eval_js: Optional[str] = None,
        concurrency: int = 5,
        timeout: int = 20,
        stealth: bool = False,
    ) -> Dict[str, Any]:
        """Scrapes multiple URLs in parallel using Obscura worker processes."""
        self.obscura_bin = self.obscura_bin or self._find_obscura()
        if not self.obscura_bin:
            return {"status": "failed", "error": "Obscura browser is not installed."}
        if not urls:
            return {"status": "failed", "error": "No URLs provided."}

        norm_urls = [u if u.startswith(("http://", "https://")) else f"https://{u}" for u in urls]
        cmd = [self.obscura_bin]
        if stealth:
            cmd.append("--stealth")
        cmd.extend(["scrape", *norm_urls, "--concurrency", str(max(1, int(concurrency))), "--format", "json", "--quiet"])
        if eval_js:
            cmd.extend(["--eval", eval_js])

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=max(int(timeout) + 15, 30))
            if proc.returncode != 0:
                return {"status": "failed", "engine": "obscura", "error": (proc.stderr or proc.stdout).strip()[:500]}
            try:
                parsed = json.loads(proc.stdout)
            except json.JSONDecodeError:
                parsed = proc.stdout.strip()
            return {"status": "success", "engine": "obscura", "results": parsed}
        except Exception as e:
            return {"status": "failed", "engine": "obscura", "error": str(e)}

    def start_obscura_cdp(
        self,
        port: int = 9222,
        stealth: bool = False,
        allow_private_network: bool = False,
        workers: int = 1,
    ) -> Dict[str, Any]:
        """Starts a local loopback Obscura CDP WebSocket server for Playwright/Puppeteer agents."""
        self.obscura_bin = self.obscura_bin or self._find_obscura()
        if not self.obscura_bin:
            return {"status": "failed", "error": "Obscura browser is not installed."}

        with self._cdp_lock:
            if self._cdp_proc is not None and self._cdp_proc.poll() is None:
                return {
                    "status": "already_running",
                    "port": self._cdp_port,
                    "cdp_url": f"ws://127.0.0.1:{self._cdp_port}/devtools/browser",
                }
            cmd = [self.obscura_bin, "serve", "--port", str(int(port)), "--workers", str(max(1, int(workers)))]
            if stealth:
                cmd.append("--stealth")
            if allow_private_network:
                cmd.append("--allow-private-network")
            try:
                self._cdp_proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self._cdp_port = int(port)
                return {
                    "status": "started",
                    "pid": self._cdp_proc.pid,
                    "port": self._cdp_port,
                    "cdp_url": f"ws://127.0.0.1:{self._cdp_port}/devtools/browser",
                    "stealth": stealth,
                }
            except Exception as e:
                return {"status": "failed", "error": str(e)}

    def stop_obscura_cdp(self) -> Dict[str, Any]:
        """Stops the managed Obscura CDP server if running."""
        with self._cdp_lock:
            proc = self._cdp_proc
            self._cdp_proc = None
            self._cdp_port = None
        if proc is None or proc.poll() is not None:
            return {"status": "not_running"}
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        return {"status": "stopped"}

    # ==================== NATIVE DESKTOP BROWSER CONTROL ====================

    def open_url_in_browser(self, url: str, new_tab: bool = True) -> Dict[str, Any]:
        """
        Opens a URL in the user's desktop browser (Firefox / Chrome).
        """
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        try:
            subprocess.Popen(["xdg-open", url], start_new_session=True)
            time.sleep(0.3)
            return {
                "status": "success",
                "opened_url": url,
                "browser": self.active_browser,
                "action": "open_url"
            }
        except Exception as e:
            return {"error": str(e), "status": "failed"}

    def focus_browser(self) -> Dict[str, Any]:
        """Brings the active browser window to the foreground."""
        for b in ["Firefox", "Chrome", "Chromium", "Brave"]:
            res = self.gui.focus_window(b)
            if res.get("status") == "success":
                return {"status": "success", "focused_browser": b}
        return {"error": "No open browser window found to focus", "status": "failed"}

    def new_tab(self, url: Optional[str] = None) -> Dict[str, Any]:
        """Opens a new tab in the active browser, optionally navigating to a URL."""
        self.focus_browser()
        time.sleep(0.2)
        self.gui.hotkey("ctrl+t")
        time.sleep(0.2)

        if url:
            self.gui.type_text(url)
            time.sleep(0.05)
            self.gui.press_key("Return")

        return {"status": "success", "action": "new_tab", "url": url}

    def close_current_tab(self) -> Dict[str, Any]:
        """Closes the currently active browser tab."""
        self.focus_browser()
        time.sleep(0.15)
        self.gui.hotkey("ctrl+w")
        return {"status": "success", "action": "close_tab"}

    def switch_tab(self, direction: str = "next") -> Dict[str, Any]:
        """Switches to next or previous tab."""
        self.focus_browser()
        time.sleep(0.15)
        if direction.lower() in ["prev", "previous", "left"]:
            self.gui.hotkey("ctrl+Page_Up")
        else:
            self.gui.hotkey("ctrl+Page_Down")
        return {"status": "success", "action": f"switch_tab_{direction}"}

    def scroll_page(self, direction: str = "down", amount: int = 3) -> Dict[str, Any]:
        """Scrolls the current webpage up or down."""
        self.focus_browser()
        key = "Page_Down" if direction.lower() == "down" else "Page_Up"
        for _ in range(max(1, amount)):
            self.gui.press_key(key)
            time.sleep(0.1)
        return {"status": "success", "scrolled": direction, "times": amount}

    def search_web(self, query: str) -> Dict[str, Any]:
        """Performs a web search in the desktop browser."""
        encoded = urllib.parse.quote_plus(query)
        search_url = f"https://www.google.com/search?q={encoded}"
        return self.open_url_in_browser(search_url)

    # ==================== LIGHTWEIGHT CONTENT EXTRACTOR ====================

    def fetch_page_content(self, url: str, prefer_obscura: bool = True) -> Dict[str, Any]:
        """
        Fetches web page content using Obscura (JS/V8 rendered) when installed,
        or falls back to direct HTTP HTML extraction (<5MB RAM).
        """
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        if prefer_obscura and self._find_obscura():
            obs = self.fetch_with_obscura(url, dump="text", timeout=12)
            if obs.get("status") == "success":
                text = obs.get("content", "")
                snippet = text[:2500] + ("..." if len(text) > 2500 else "")
                return {
                    "status": "success",
                    "engine": "obscura",
                    "url": url,
                    "title": "",
                    "latency_ms": obs.get("latency_ms"),
                    "text_snippet": snippet,
                    "links": [],
                }

        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/119.0"}
            )
            with urllib.request.urlopen(req, timeout=12) as response:
                html = response.read().decode("utf-8", errors="ignore")

            title_m = _TITLE_RE.search(html)
            title = title_m.group(1).strip() if title_m else "No Title"

            clean_html = _SCRIPT_STYLE_RE.sub("", html)
            clean_html = _COMMENT_RE.sub("", clean_html)

            links = []
            for match in _LINK_RE.finditer(clean_html):
                href, text = match.group(1), _TAG_RE.sub("", match.group(2)).strip()
                if text and len(links) < 25:
                    links.append({"text": text, "url": href})

            text = _WS_RE.sub(" ", _TAG_RE.sub(" ", clean_html)).strip()
            snippet = text[:2500] + ("..." if len(text) > 2500 else "")

            return {
                "status": "success",
                "engine": "urllib",
                "url": url,
                "title": title,
                "text_snippet": snippet,
                "links": links
            }
        except Exception as e:
            return {"error": str(e), "status": "failed", "url": url}
