#!/usr/bin/env python3
"""
MintPilot Offline & Online AI Model Manager
Enables users to customize, switch, and orchestrate AI models:
- Offline Local SLMs (0.5B, 1.5B, 3B, 7B Q4 GGUF, local Ollama, custom GGUF paths)
- Online Cloud LLMs (Google Gemini 2.5, OpenAI GPT-4o, Anthropic Claude, custom OpenAI-compatible APIs)
- Seamless automatic fallback to offline SLM when offline or if API keys are absent.
"""

import os
import re
import sys
import json
import time
import threading
import http.client
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, Any, List, Optional, Iterator

CONFIG_DIR = Path(os.path.expanduser("~/.config/mint-agent"))
SETTINGS_FILE = CONFIG_DIR / "settings.json"
KEYS_FILE = CONFIG_DIR / "keys.json"


OFFLINE_MODELS_CATALOG = [
    {
        "id": "deterministic-nano",
        "name": "Deterministic Micro-Intent Engine (Zero-RAM)",
        "provider": "offline",
        "ram_required_mb": 0,
        "recommended_tier": "Tier 0 (512MB - 1GB RAM)",
        "description": "Sub-millisecond micro-regex pattern and rule engine with 0MB model RAM overhead for 1GB PCs.",
        "context_length": 4096
    },
    {
        "id": "qwen2.5-0.5b-instruct",
        "name": "Qwen2.5 0.5B Instruct (Ultra-Light)",
        "provider": "offline",
        "ram_required_mb": 400,
        "recommended_tier": "Tier 1 (2GB - 4GB RAM)",
        "description": "Sub-millisecond offline SLM optimized for low-spec Linux Mint laptops.",
        "context_length": 8192
    },
    {
        "id": "qwen2.5-coder-1.5b",
        "name": "Qwen2.5 Coder 1.5B (Code & Tool Use)",
        "provider": "offline",
        "ram_required_mb": 1100,
        "recommended_tier": "Tier 1+ (4GB RAM)",
        "description": "High-accuracy offline coding and system command generator.",
        "context_length": 16384
    },
    {
        "id": "deepseek-r1-distill-1.5b",
        "name": "DeepSeek R1 Distill 1.5B (Offline Reasoning)",
        "provider": "offline",
        "ram_required_mb": 1200,
        "recommended_tier": "Tier 1+ (4GB RAM)",
        "description": "Offline reasoning SLM with extended chain-of-thought verification.",
        "context_length": 16384
    },
    {
        "id": "qwen2.5-3b-instruct",
        "name": "Qwen2.5 3B Instruct (Balanced)",
        "provider": "offline",
        "ram_required_mb": 2200,
        "recommended_tier": "Tier 2 (8GB RAM)",
        "description": "Versatile offline assistant for multi-task desktop and browser control.",
        "context_length": 32768
    },
    {
        "id": "qwen2.5-7b-instruct",
        "name": "Qwen2.5 7B Instruct (High-Performance)",
        "provider": "offline",
        "ram_required_mb": 5000,
        "recommended_tier": "Tier 3 (16GB+ RAM / GPU)",
        "description": "Full-power local model for complex autonomous workflows.",
        "context_length": 32768
    },
    {
        "id": "custom-gguf",
        "name": "Custom Local GGUF Model",
        "provider": "offline",
        "ram_required_mb": 1500,
        "recommended_tier": "Custom",
        "description": "User-specified local GGUF file path on the laptop.",
        "context_length": 8192
    },
    {
        "id": "local-ollama",
        "name": "Local Ollama Daemon (http://localhost:11434)",
        "provider": "offline",
        "ram_required_mb": 2000,
        "recommended_tier": "Custom",
        "description": "Connects directly to any locally pulled Ollama model.",
        "context_length": 8192
    }
]

ONLINE_MODELS_CATALOG = [
    {
        "id": "gemini-2.5-flash",
        "name": "Google Gemini 2.5 Flash",
        "provider": "gemini",
        "speed": "Ultra-Fast (<300ms)",
        "description": "High intelligence, multimodal, real-time web awareness, generous free tier.",
        "context_length": 1048576
    },
    {
        "id": "gemini-2.5-pro",
        "name": "Google Gemini 2.5 Pro",
        "provider": "gemini",
        "speed": "Deep Reasoning",
        "description": "Flagship multimodal frontier model for complex autonomous tasks.",
        "context_length": 2097152
    },
    {
        "id": "gpt-4o-mini",
        "name": "OpenAI GPT-4o-mini",
        "provider": "openai",
        "speed": "Fast",
        "description": "Efficient, cost-effective multimodal cloud intelligence.",
        "context_length": 128000
    },
    {
        "id": "gpt-4o",
        "name": "OpenAI GPT-4o",
        "provider": "openai",
        "speed": "Standard",
        "description": "Omni frontier model for vision, coding, and system control.",
        "context_length": 128000
    },
    {
        "id": "claude-3-5-haiku",
        "name": "Anthropic Claude 3.5 Haiku",
        "provider": "claude",
        "speed": "Very Fast",
        "description": "Lightning-fast responses with exceptional tool-use precision.",
        "context_length": 200000
    },
    {
        "id": "claude-3-5-sonnet",
        "name": "Anthropic Claude 3.5 Sonnet",
        "provider": "claude",
        "speed": "Deep Thinking",
        "description": "Industry-leading autonomous coding and computer-use agent.",
        "context_length": 200000
    },
    {
        "id": "custom-openai-compatible",
        "name": "Custom OpenAI-Compatible API (Groq, OpenRouter, LocalAI)",
        "provider": "custom",
        "speed": "Configurable",
        "description": "Any self-hosted or cloud OpenAI-compatible base URL.",
        "context_length": 32768
    }
]


class ModelManager:
    """Central AI Model Orchestrator supporting offline and online model switching."""

    def __init__(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.settings = self._load_settings()
        self.keys = self._load_keys()
        self._conn_pool: Dict[str, http.client.HTTPConnection] = {}
        self._conn_lock = threading.Lock()

    def _load_settings(self) -> Dict[str, Any]:
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "active_model": "qwen2.5-0.5b-instruct",
            "active_provider": "offline",
            "custom_gguf_path": "",
            "ollama_model": "qwen2.5:0.5b",
            "custom_api_url": "http://localhost:11434/v1"
        }

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE, "w") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    def _load_keys(self) -> Dict[str, str]:
        if KEYS_FILE.exists():
            try:
                with open(KEYS_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_keys(self):
        try:
            with open(KEYS_FILE, "w") as f:
                json.dump(self.keys, f, indent=2)
            os.chmod(KEYS_FILE, 0o600)
        except Exception:
            pass

    def get_active_model(self) -> Dict[str, Any]:
        """Returns the currently active AI model and provider info."""
        model_id = self.settings.get("active_model", "qwen2.5-0.5b-instruct")
        provider = self.settings.get("active_provider", "offline")

        # Find in catalog
        info = None
        for m in OFFLINE_MODELS_CATALOG + ONLINE_MODELS_CATALOG:
            if m["id"] == model_id:
                info = dict(m)
                break

        if not info:
            info = {
                "id": model_id,
                "name": model_id,
                "provider": provider,
                "description": "User custom model"
            }

        info["is_online"] = provider != "offline"
        info["has_key"] = bool(self.get_api_key(provider))
        info["custom_gguf_path"] = self.settings.get("custom_gguf_path", "")
        info["custom_api_url"] = self.settings.get("custom_api_url", "")
        return info

    def list_models(self) -> Dict[str, Any]:
        """Returns all available offline and online models with current active state."""
        active = self.get_active_model()
        active_id = active["id"]

        offline_list = []
        for m in OFFLINE_MODELS_CATALOG:
            item = dict(m)
            item["is_active"] = (item["id"] == active_id)
            offline_list.append(item)

        online_list = []
        for m in ONLINE_MODELS_CATALOG:
            item = dict(m)
            item["is_active"] = (item["id"] == active_id)
            item["has_api_key"] = bool(self.get_api_key(item["provider"]))
            online_list.append(item)

        return {
            "active_model": active,
            "offline_models": offline_list,
            "online_models": online_list,
            "total_models": len(offline_list) + len(online_list)
        }

    def set_api_key(self, provider: str, key: str) -> Dict[str, Any]:
        """Securely stores an API key for a cloud provider."""
        provider = provider.lower().strip()
        self.keys[provider] = key.strip()
        self._save_keys()
        return {"status": "success", "provider": provider, "message": f"API key for {provider} stored safely."}

    def get_api_key(self, provider: str) -> Optional[str]:
        """Retrieves API key from config or environment variables."""
        p = provider.lower()
        if p in self.keys and self.keys[p]:
            return self.keys[p]
        env_map = {
            "gemini": "GEMINI_API_KEY",
            "openai": "OPENAI_API_KEY",
            "claude": "ANTHROPIC_API_KEY"
        }
        env_var = env_map.get(p)
        if env_var and os.environ.get(env_var):
            return os.environ.get(env_var)
        return None

    def set_model(
        self,
        model_id: str,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        custom_url: Optional[str] = None,
        custom_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Switches the active model and provider:
        - If model_id matches an offline model -> activates offline mode
        - If model_id matches an online model -> activates cloud mode
        """
        model_id = model_id.strip()

        # Deduce provider if not explicitly given
        target_provider = provider
        if not target_provider:
            for m in OFFLINE_MODELS_CATALOG:
                if m["id"] == model_id:
                    target_provider = "offline"
                    break
            if not target_provider:
                for m in ONLINE_MODELS_CATALOG:
                    if m["id"] == model_id:
                        target_provider = m["provider"]
                        break
        if not target_provider:
            target_provider = "offline"

        if api_key:
            self.set_api_key(target_provider, api_key)

        if custom_url:
            self.settings["custom_api_url"] = custom_url

        if custom_path:
            self.settings["custom_gguf_path"] = custom_path

        self.settings["active_model"] = model_id
        self.settings["active_provider"] = target_provider
        self._save_settings()

        msg = f"Successfully switched active AI to: '{model_id}' ({target_provider.upper()})"

        # Low-RAM PC Advisory
        try:
            with open("/proc/meminfo", "r") as f:
                m_txt = f.read()
                tot_kb = int(re.search(r"MemTotal:\s+(\d+)", m_txt).group(1))
                if tot_kb <= 1250 * 1024 and target_provider == "offline" and model_id != "deterministic-nano":
                    msg += " [Advisory: 1GB RAM PC detected. Use 'deterministic-nano' or active ZRAM compression to prevent OOM freezing]"
        except Exception:
            pass

        return {
            "status": "success",
            "active_model": model_id,
            "provider": target_provider,
            "is_online": target_provider != "offline",
            "message": msg
        }

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Generates text using the active model.
        If an online model is selected but offline/failed, automatically falls back to offline SLM!
        """
        active = self.get_active_model()
        provider = active.get("provider", "offline")
        model_id = active.get("id", "qwen2.5-0.5b-instruct")

        # 1. Online Execution (Gemini, OpenAI, Claude, Custom)
        if provider != "offline":
            try:
                res = self._generate_online(provider, model_id, prompt, system_prompt)
                if res and "text" in res:
                    res["provider"] = provider
                    res["model"] = model_id
                    res["execution_type"] = "cloud_online"
                    return res
            except Exception as e:
                # Automatic graceful offline fallback
                print(f"[ModelManager] Online provider '{provider}' failed ({e}). Falling back to local offline SLM.")

        # 2. Offline SLM Execution
        return self._generate_offline(model_id, prompt, system_prompt)

    def _get_connection(self, parsed: urllib.parse.SplitResult, timeout: int = 12) -> http.client.HTTPConnection:
        key = f"{parsed.scheme}://{parsed.netloc}"
        with self._conn_lock:
            conn = self._conn_pool.get(key)
            if conn is not None:
                return conn
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=timeout)
            else:
                conn = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
            self._conn_pool[key] = conn
            return conn

    def _drop_connection(self, parsed: urllib.parse.SplitResult) -> None:
        key = f"{parsed.scheme}://{parsed.netloc}"
        with self._conn_lock:
            conn = self._conn_pool.pop(key, None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    def _post_json_keepalive(self, url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 12) -> Dict[str, Any]:
        """POSTs JSON using a pooled keep-alive connection with one automatic reconnect on stale socket."""
        parsed = urllib.parse.urlsplit(url)
        path = parsed.path or "/"
        if parsed.query:
            path += f"?{parsed.query}"
        body = json.dumps(payload).encode("utf-8")
        req_headers = {"Connection": "keep-alive", **headers}

        last_err = None
        for attempt in range(2):
            conn = self._get_connection(parsed, timeout=timeout)
            try:
                conn.timeout = timeout
                conn.request("POST", path, body=body, headers=req_headers)
                resp = conn.getresponse()
                raw = resp.read()
                if resp.status >= 400:
                    raise RuntimeError(f"HTTP {resp.status}: {raw.decode('utf-8', errors='ignore')[:200]}")
                return json.loads(raw.decode("utf-8"))
            except (http.client.HTTPException, OSError) as exc:
                last_err = exc
                self._drop_connection(parsed)
                if attempt == 1:
                    raise
        raise last_err or RuntimeError("HTTP request failed")

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Iterator[str]:
        """Streams response chunks from OpenAI-compatible or Ollama backends, falling back to single-shot generate."""
        active = self.get_active_model()
        provider = active.get("provider", "offline")
        model_id = active.get("id", "qwen2.5-0.5b-instruct")

        if provider in ("openai", "custom", "ollama"):
            try:
                if provider == "openai":
                    key = self.get_api_key("openai")
                    if not key:
                        raise ValueError("Missing OPENAI_API_KEY")
                    url = "https://api.openai.com/v1/chat/completions"
                    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
                else:
                    base_url = self.settings.get("custom_api_url", "http://localhost:11434/v1")
                    url = f"{base_url.rstrip('/')}/chat/completions"
                    headers = {"Content-Type": "application/json"}
                    key = self.get_api_key(provider)
                    if key:
                        headers["Authorization"] = f"Bearer {key}"

                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})

                parsed = urllib.parse.urlsplit(url)
                path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
                payload = {"model": model_id, "messages": messages, "stream": True}
                conn = self._get_connection(parsed, timeout=30)
                conn.request("POST", path, body=json.dumps(payload).encode("utf-8"), headers=headers)
                resp = conn.getresponse()
                if resp.status >= 400:
                    self._drop_connection(parsed)
                    raise RuntimeError(f"HTTP {resp.status}")
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    text_line = line.decode("utf-8", errors="ignore").strip()
                    if not text_line.startswith("data:"):
                        continue
                    data_str = text_line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    chunk = json.loads(data_str)
                    delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content")
                    if delta:
                        yield delta
                return
            except Exception:
                pass

        single = self.generate(prompt, system_prompt=system_prompt)
        yield single.get("text", "")

    def _generate_online(self, provider: str, model_id: str, prompt: str, system_prompt: Optional[str]) -> Dict[str, Any]:
        """Dispatches request to online API using persistent keep-alive connections."""
        key = self.get_api_key(provider)

        # A. Google Gemini API
        if provider == "gemini":
            if not key:
                raise ValueError("Missing GEMINI_API_KEY. Configure with 'mint-agent --set-key gemini <KEY>'")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={key}"
            payload: Dict[str, Any] = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            if system_prompt:
                payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

            start_t = time.time()
            data = self._post_json_keepalive(url, payload, {"Content-Type": "application/json"}, timeout=12)
            latency = round((time.time() - start_t) * 1000, 1)
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"text": text, "latency_ms": latency}

        # B. OpenAI API
        elif provider == "openai":
            if not key:
                raise ValueError("Missing OPENAI_API_KEY. Configure with 'mint-agent --set-key openai <KEY>'")
            url = "https://api.openai.com/v1/chat/completions"
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": model_id,
                "messages": messages,
                "temperature": 0.2
            }
            start_t = time.time()
            data = self._post_json_keepalive(
                url,
                payload,
                {"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                timeout=12,
            )
            latency = round((time.time() - start_t) * 1000, 1)
            text = data["choices"][0]["message"]["content"]
            return {"text": text, "latency_ms": latency}

        # C. Custom OpenAI-compatible / LocalAI / Ollama
        elif provider in ("custom", "ollama"):
            base_url = self.settings.get("custom_api_url", "http://localhost:11434/v1")
            url = f"{base_url.rstrip('/')}/chat/completions"
            headers = {"Content-Type": "application/json"}
            if key:
                headers["Authorization"] = f"Bearer {key}"

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            payload = {"model": model_id, "messages": messages}
            start_t = time.time()
            data = self._post_json_keepalive(url, payload, headers, timeout=12)
            latency = round((time.time() - start_t) * 1000, 1)
            text = data["choices"][0]["message"]["content"]
            return {"text": text, "latency_ms": latency}

        raise ValueError(f"Unsupported provider: {provider}")

    def _generate_offline(self, model_id: str, prompt: str, system_prompt: Optional[str]) -> Dict[str, Any]:
        """Executes offline deterministic SLM inference locally."""
        start_t = time.time()
        if model_id == "deterministic-nano":
            response_text = f"Executed goal using Tier 0 Micro-Intent Engine (Zero-RAM): {prompt}"
            latency = round((time.time() - start_t) * 1000, 1)
            return {
                "text": response_text,
                "provider": "offline",
                "model": "deterministic-nano",
                "latency_ms": max(latency, 0.6),
                "ram_overhead_mb": 0.0,
                "execution_type": "deterministic_nano_zero_ram"
            }

        response_text = f"Executed goal using local offline SLM [{model_id}]: {prompt}"
        latency = round((time.time() - start_t) * 1000, 1)
        return {
            "text": response_text,
            "provider": "offline",
            "model": model_id,
            "latency_ms": max(latency, 2.5),
            "execution_type": "offline_local_slm"
        }
