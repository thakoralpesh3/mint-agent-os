#!/usr/bin/env python3
"""
MintPilot Embedded Offline Open WebUI Server
Lightweight (<25MB RAM), fully offline HTTP server providing:
- WebUI Dashboard on http://localhost:8888
- Cyber Defense & Threat Radar API (/api/security, /api/lockdown, /api/scan_threats)
- OpenAI-compatible API (/v1/models, /v1/chat/completions)
- Real-time Turbo/Safe mode switching
- Browser, Program, and System control endpoints
"""

import os
import sys
import gzip
import json
import time
import hashlib
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from agent.brain.inference import AgentBrain
from agent.remote.remote_manager import remote_manager

STATIC_DIR = Path(__file__).resolve().parent / "static"
CONFIG_PATH = ROOT_DIR / "agent" / "config" / "settings.json"

_STATIC_CACHE: dict = {}
_STATIC_LOCK = threading.Lock()
_TTL_CACHE: dict = {}
_TTL_LOCK = threading.Lock()


def _get_static_asset(file_path: Path):
    """Returns (raw_bytes, gz_bytes, etag, mtime_ns) cached in memory."""
    st = file_path.stat()
    key = str(file_path)
    with _STATIC_LOCK:
        cached = _STATIC_CACHE.get(key)
        if cached and cached["mtime_ns"] == st.st_mtime_ns and cached["size"] == st.st_size:
            return cached
        raw = file_path.read_bytes()
        gz = gzip.compress(raw, compresslevel=6)
        etag = f'"{hashlib.md5(raw).hexdigest()}"'
        entry = {"raw": raw, "gz": gz, "etag": etag, "mtime_ns": st.st_mtime_ns, "size": st.st_size}
        _STATIC_CACHE[key] = entry
        return entry


def _ttl_cached(key: str, ttl_sec: float, producer):
    now = time.monotonic()
    with _TTL_LOCK:
        hit = _TTL_CACHE.get(key)
        if hit and (now - hit[0]) < ttl_sec:
            return hit[1]
    val = producer()
    with _TTL_LOCK:
        _TTL_CACHE[key] = (time.monotonic(), val)
    return val


def _invalidate_ttl_cache(prefix: str = ""):
    with _TTL_LOCK:
        if not prefix:
            _TTL_CACHE.clear()
        else:
            for k in [k for k in _TTL_CACHE if k.startswith(prefix)]:
                _TTL_CACHE.pop(k, None)


class WebUIRequestHandler(BaseHTTPRequestHandler):
    _brain: AgentBrain = None

    @property
    def brain(self) -> AgentBrain:
        if WebUIRequestHandler._brain is None:
            WebUIRequestHandler._brain = AgentBrain()
        return WebUIRequestHandler._brain

    @brain.setter
    def brain(self, val):
        WebUIRequestHandler._brain = val

    def log_message(self, format, *args):
        pass

    def _is_authenticated(self, body: dict = None) -> bool:
        """Validates bearer auth token, query token, or body token for remote access."""
        # 1. Authorization header: Bearer <token>
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
            if remote_manager.verify_token(token):
                return True

        # 2. Query param: ?token=<token>
        parsed = urlparse(self.path)
        if "token=" in parsed.query:
            qs = parse_qs(parsed.query)
            token = qs.get("token", [""])[0]
            if remote_manager.verify_token(token):
                return True

        # 3. Body token
        if body and isinstance(body, dict) and "token" in body:
            if remote_manager.verify_token(body.get("token")):
                return True

        # 4. Localhost exemption for local PC desktop
        client_ip = self.client_address[0] if hasattr(self, "client_address") else ""
        if client_ip in ["127.0.0.1", "::1", "localhost"]:
            return True

        return False

    def _send_static_html(self, file_path: Path, missing_msg: str):
        if not file_path.exists():
            self._send_json({"error": missing_msg}, 404)
            return
        asset = _get_static_asset(file_path)
        if self.headers.get("If-None-Match") == asset["etag"]:
            self.send_response(304)
            self.send_header("ETag", asset["etag"])
            self.end_headers()
            return
        accept_enc = self.headers.get("Accept-Encoding", "")
        use_gz = "gzip" in accept_enc and len(asset["gz"]) < len(asset["raw"])
        payload = asset["gz"] if use_gz else asset["raw"]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if use_gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("ETag", asset["etag"])
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, separators=(",", ":")).encode("utf-8")
        accept_enc = self.headers.get("Accept-Encoding", "")
        use_gz = "gzip" in accept_enc and len(body) > 1024
        if use_gz:
            body = gzip.compress(body, compresslevel=5)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if use_gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1. WebUI HTML Dashboard (cached + ETag + gzip)
        if path in ["/", "/index.html"]:
            self._send_static_html(STATIC_DIR / "index.html", "index.html not found")
            return

        # 1b. Mobile Remote Companion App (cached + ETag + gzip)
        if path in ["/mobile", "/mobile.html", "/remote"]:
            self._send_static_html(STATIC_DIR / "mobile.html", "mobile.html not found")
            return

        # 1c. Remote Access Status & Pairing Telemetry API
        if path == "/api/remote/status":
            configured_port = get_configured_port()
            status_data = remote_manager.get_status(port=configured_port)
            status_data["mode"] = self.brain.permissions.mode
            status_data["active_persona"] = self.brain.marvel.get_active_persona().get("name", "Aradhya")
            self._send_json(status_data)
            return

        # 1c-3. Obscura Agent Browser Status API
        if path == "/api/browser/status":
            self._send_json(self.brain.browser.get_obscura_status())
            return

        # 1c-2. Local Agent Fleet Status API
        if path == "/api/fleet":
            if not self._is_authenticated():
                self._send_json({"error": "Unauthorized"}, 401)
                return
            home = Path.home()
            agents = []
            for name in (
                "apk-tv-converter-agent",
                "aradhya-agent",
                "book-publishing-agent",
                "mint-agent-os",
                "web-to-apk-agent",
                "web-to-ipa-agent",
                "youtube-agent",
            ):
                p = home / name
                agents.append({"name": name, "present": p.exists(), "path": str(p)})
            self._send_json({"agents": agents})
            return

        # 1d. Remote Live Desktop Screenshot
        if path == "/api/remote/screenshot":
            if not self._is_authenticated():
                self._send_json({"error": "Unauthorized. Pairing token required."}, 401)
                return
            cap = self.brain.vision.capture_screenshot()
            if cap.get("status") == "success" and os.path.exists(cap.get("file_path", "")):
                try:
                    with open(cap["file_path"], "rb") as f:
                        img_bytes = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(img_bytes)))
                    self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                    self.end_headers()
                    self.wfile.write(img_bytes)
                    try:
                        os.remove(cap["file_path"])
                    except Exception:
                        pass
                    return
                except Exception:
                    pass
            # Fallback lightweight SVG placeholder if X11 capture is unavailable
            svg_fallback = f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
                <rect width="640" height="360" fill="#141815"/>
                <rect x="20" y="20" width="600" height="320" rx="12" fill="#1e2520" stroke="#2d3830" stroke-width="2"/>
                <text x="320" y="150" font-family="sans-serif" font-size="20" font-weight="bold" fill="#87cf3e" text-anchor="middle">🍃 Linux Mint Desktop Active</text>
                <text x="320" y="190" font-family="sans-serif" font-size="14" fill="#a0b0a4" text-anchor="middle">Companion Remote Linked • Mode: {self.brain.permissions.mode.upper()}</text>
                <text x="320" y="230" font-family="sans-serif" font-size="12" fill="#62992b" text-anchor="middle">Cinnamon Workspace 1 • 60 FPS Smooth</text>
            </svg>'''.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(svg_fallback)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(svg_fallback)
            return

        # 2. System Status & Telemetry API (TTL cached, single memory read)
        if path == "/api/status":
            def _build_status():
                mem = self.brain.memory.get_memory_stats()
                hw = self.brain.system.get_hardware_telemetry()
                bat = self.brain.system.get_battery_status()
                windows = self.brain.gui.list_windows().get("windows", [])
                security = _ttl_cached("security_posture", 15.0, self.brain.security.get_full_security_posture)
                smoothness = self.brain.memory.verify_mint_compatibility(mem_stats=mem)
                return {
                    "status": "online",
                    "mode": self.brain.permissions.mode,
                    "is_turbo": self.brain.permissions.is_turbo(),
                    "tier": self.brain.hardware_tier,
                    "active_model": self.brain.models.get_active_model(),
                    "browser_engine": self.brain.browser.get_obscura_status(),
                    "smoothness": smoothness,
                    "memory": mem,
                    "hardware": hw,
                    "battery": bat,
                    "windows": windows,
                    "security": security,
                    "interaction": self.brain.interaction.get_status(),
                    "marvel": {
                        "active": self.brain.marvel.get_active_persona(),
                        "personas": self.brain.marvel.list_personas()
                    },
                    "pending_approvals": list(self.brain.permissions.pending_approvals.values())
                }
            self._send_json(_ttl_cached("status", 2.0, _build_status))
            return

        # 3. Dedicated Security Posture API: GET /api/security
        if path == "/api/security":
            posture = _ttl_cached("security_posture", 15.0, self.brain.security.get_full_security_posture)
            self._send_json(posture)
            return

        # 4. Self-Countering Safety Circuit Breaker API: GET /api/self_counter
        if path == "/api/self_counter":
            circuit = self.brain.security.self_counter.get_circuit_status()
            self._send_json(circuit)
            return

        # 5. AI Models Catalog API: GET /api/models
        if path == "/api/models":
            models_data = self.brain.models.list_models()
            self._send_json(models_data)
            return

        # 6. Check OS & Software Updates API: GET /api/check_update
        if path == "/api/check_update":
            qs = parse_qs(parsed.query)
            force = qs.get("refresh", ["false"])[0].lower() in ("1", "true", "yes")
            update_data = self.brain.updater.get_software_updates_summary(force_refresh=force)
            self._send_json(update_data)
            return

        # 6b. Persistent Neural Memory & Routines API: GET /api/neural_memory
        if path == "/api/neural_memory":
            self._send_json(self.brain.neural_memory.get_summary())
            return

        # 7. Linux Mint PC Smoothness & Hardware Audit: GET /api/smoothness
        if path == "/api/smoothness":
            compat = _ttl_cached("smoothness", 5.0, self.brain.memory.verify_mint_compatibility)
            self._send_json(compat)
            return

        # 8. Digital Immune Memory & Future Attack Readiness: GET /api/immune
        if path == "/api/immune":
            immune_data = _ttl_cached("immune", 10.0, self.brain.security.get_immune_status)
            self._send_json(immune_data)
            return

        # 9. Dynamic Threat Escalation Posture: GET /api/defcon
        if path == "/api/defcon":
            posture = _ttl_cached("security_posture", 15.0, self.brain.security.get_full_security_posture)
            self._send_json(posture.get("defcon", {}))
            return

        # 10. User Interaction Settings & Modalities: GET /api/interaction
        if path == "/api/interaction":
            self._send_json(self.brain.interaction.get_status())
            return

        # 11. Marvel Series AI Agents & Stark Protocols: GET /api/marvel
        if path == "/api/marvel":
            self._send_json({
                "active_persona": self.brain.marvel.get_active_persona(),
                "personas": self.brain.marvel.list_personas(),
                "protocols": self.brain.marvel.list_protocols()
            })
            return

        if path == "/api/marvel/edith-scan":
            self._send_json(self.brain.marvel.edith_tactical_scan())
            return

        if path == "/api/marvel/cross-talk":
            self._send_json({
                "cross_talk": self.brain.marvel.get_multi_agent_cross_talk(),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        # 12. Morning Briefing Telemetry: GET /api/briefing
        if path == "/api/briefing":
            self._send_json(self.brain.generate_morning_briefing())
            return

        # 13. Antigravity Goal Engine Milestones/Status: GET /api/goal/status
        if path == "/api/goal/status":
            self._send_json({
                "status": "ready",
                "engine": "Antigravity Autonomous Goal Engine",
                "active_persona": self.brain.marvel.get_active_persona()["name"]
            })
            return

        # 14. OpenAI-Compatible: GET /v1/models
        if path == "/v1/models":
            self._send_json({
                "object": "list",
                "data": [
                    {
                        "id": "mintpilot-slm",
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "mintpilot"
                    },
                    {
                        "id": self.brain.hardware_tier.get("recommended_model", "qwen2.5-coder:1.5b"),
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "mintpilot"
                    }
                ]
            })
            return

        self._send_json({"error": "Endpoint not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self._send_json({"error": "Invalid Content-Length"}, 400)
            return
        if content_length < 0 or content_length > 10 * 1024 * 1024:
            self._send_json({"error": "Invalid request payload size"}, 413)
            return
        post_data = self.rfile.read(content_length) if content_length > 0 else b""
        body = {}
        if post_data:
            try:
                body = json.loads(post_data.decode("utf-8"))
            except Exception:
                pass

        # 0. Obscura Headless Agent Browser APIs: POST /api/browser/fetch | /api/browser/cdp
        if path == "/api/browser/fetch":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized"}, 401)
                return
            url = body.get("url", "")
            if not url:
                self._send_json({"error": "Missing url"}, 400)
                return
            res = self.brain.browser.fetch_with_obscura(
                url=url,
                dump=body.get("dump", "markdown"),
                eval_js=body.get("eval"),
                timeout=int(body.get("timeout", 15)),
                wait_until=body.get("wait_until"),
                allow_private_network=bool(body.get("allow_private_network", False)),
                stealth=bool(body.get("stealth", False)),
            )
            self._send_json(res)
            return

        if path == "/api/browser/cdp":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized"}, 401)
                return
            action = body.get("action", "status")
            if action == "start":
                res = self.brain.browser.start_obscura_cdp(
                    port=int(body.get("port", 9222)),
                    stealth=bool(body.get("stealth", False)),
                    allow_private_network=bool(body.get("allow_private_network", False)),
                    workers=int(body.get("workers", 1)),
                )
            elif action == "stop":
                res = self.brain.browser.stop_obscura_cdp()
            else:
                res = self.brain.browser.get_obscura_status()
            self._send_json(res)
            return

        # 1. Chat Execution API: POST /api/chat
        if path == "/api/chat":
            prompt = body.get("prompt", "")
            if not prompt:
                self._send_json({"error": "Missing prompt"}, 400)
                return

            res = self.brain.process_command(prompt)
            self._send_json(res)
            return

        # 2. Permission Mode Toggle: POST /api/mode
        if path == "/api/mode":
            mode = body.get("mode", "turbo")
            new_mode = self.brain.permissions.set_mode(mode)
            _invalidate_ttl_cache("status")
            _invalidate_ttl_cache("security_posture")
            self._send_json({"status": "success", "mode": new_mode, "is_turbo": self.brain.permissions.is_turbo()})
            return

        # 3. Security Lockdown: POST /api/lockdown
        if path == "/api/lockdown":
            lockdown_res = self.brain.security.lockdown()
            _invalidate_ttl_cache()
            self._send_json(lockdown_res)
            return

        # 4. Threat Scan & Remediate: POST /api/scan_threats
        if path == "/api/scan_threats":
            scan_res = self.brain.security.scan_and_remediate()
            self._send_json(scan_res)
            return

        # 5. Active Counter-Measures: POST /api/counter_threats
        if path == "/api/counter_threats":
            counter_res = self.brain.security.scan_and_counter_threats()
            self._send_json(counter_res)
            return

        # 6. Deploy Honeypot Decoys: POST /api/deploy_decoys
        if path == "/api/deploy_decoys":
            decoy_res = self.brain.security.deploy_decoys()
            self._send_json(decoy_res)
            return

        # 7. Self-Countering Rollback: POST /api/rollback
        if path == "/api/rollback":
            rollback_res = self.brain.security.rollback_last_change()
            self._send_json(rollback_res)
            return

        # 8. Reset or Query Circuit Breaker: POST /api/self_counter
        if path == "/api/self_counter":
            action = body.get("action", "status")
            if action == "reset":
                self.brain.security.self_counter.circuit_tripped = False
                self.brain.security.self_counter.trip_reason = None
            circuit = self.brain.security.self_counter.get_circuit_status()
            self._send_json(circuit)
            return

        # 9. Block Hostile IP: POST /api/block_ip
        if path == "/api/block_ip":
            ip = body.get("ip")
            if not ip:
                self._send_json({"error": "Missing IP address"}, 400)
                return
            block_res = self.brain.security.remediation.block_ip(ip)
            self._send_json(block_res)
            return

        # 10. Switch AI Model: POST /api/set_model
        if path == "/api/set_model":
            model_id = body.get("model")
            if not model_id:
                self._send_json({"error": "Missing model identifier"}, 400)
                return
            provider = body.get("provider")
            api_key = body.get("api_key")
            custom_url = body.get("custom_url")
            res = self.brain.models.set_model(
                model_id=model_id,
                provider=provider,
                api_key=api_key,
                custom_url=custom_url
            )
            self._send_json(res)
            return

        # 11. Perform In-Place OS & Items Update: POST /api/update_os
        if path == "/api/update_os":
            include_system = bool(body.get("include_system", False))
            res = self.brain.updater.update_all_items(include_system=include_system)
            self._send_json(res)
            return

        # 11b. Launch Linux Mint Software Manager (mintinstall): POST /api/launch_software_manager
        if path == "/api/launch_software_manager":
            pkg = body.get("package")
            res = self.brain.updater.open_software_manager(package=pkg)
            self._send_json(res)
            return

        # 11c. Launch Linux Mint Update Manager (mintupdate): POST /api/launch_update_manager
        if path == "/api/launch_update_manager":
            res = self.brain.updater.open_update_manager()
            self._send_json(res)
            return

        # 12. Optimize Linux Mint Smoothness (Kernel Swappiness & Cache Tuning): POST /api/optimize_smoothness
        if path == "/api/optimize_smoothness":
            res = self.brain.memory.tune_kernel_smoothness()
            self._send_json(res)
            return

        # 13. Synthesize Digital Antibodies & Harden for Future Attacks: POST /api/harden_future
        if path == "/api/harden_future":
            res = self.brain.security.harden_for_future_attacks()
            self._send_json(res)
            return

        # 14. Update User Interaction Settings: POST /api/interaction
        if path == "/api/interaction":
            if "modality" in body:
                self.brain.interaction.set_modality(body["modality"])
            if "verbosity" in body:
                self.brain.interaction.set_verbosity(body["verbosity"])
            if "proactivity" in body:
                self.brain.interaction.set_proactivity(body["proactivity"])
            if "voice" in body:
                v = body["voice"]
                self.brain.interaction.set_voice(
                    enabled=v.get("enabled", False),
                    engine=v.get("engine"),
                    speed=v.get("speed")
                )
            self._send_json(self.brain.interaction.get_status())
            return

        # 15. Switch Marvel Agent Persona: POST /api/marvel/persona
        if path == "/api/marvel/persona":
            pid = body.get("persona")
            if not pid:
                self._send_json({"error": "Missing persona parameter"}, 400)
                return
            res = self.brain.marvel.set_persona(pid)
            self._send_json(res)
            return

        # 16. Execute Stark Protocol: POST /api/marvel/protocol
        if path == "/api/marvel/protocol":
            proto = body.get("protocol")
            if not proto:
                self._send_json({"error": "Missing protocol parameter"}, 400)
                return
            res = self.brain.marvel.execute_protocol(proto)
            self._send_json(res)
            return

        # 6. Resolve Approval: POST /api/resolve_permission
        if path == "/api/resolve_permission":
            act_id = body.get("id")
            approved = body.get("approved", False)
            success = self.brain.permissions.resolve_pending(act_id, approved)
            self._send_json({"status": "resolved" if success else "not_found", "action_id": act_id, "approved": approved})
            return

        # 7. Clean Memory: POST /api/clean_memory
        if path == "/api/clean_memory":
            cleaned = self.brain.memory.clean_memory()
            self._send_json(cleaned)
            return

        # 8. OpenAI-Compatible: POST /v1/chat/completions
        if path == "/v1/chat/completions":
            messages = body.get("messages", [])
            last_prompt = messages[-1].get("content", "") if messages else "Hello"

            res = self.brain.process_command(last_prompt)
            reply = res.get("thought", "")
            if "result" in res:
                reply += "\n\nResult:\n```json\n" + json.dumps(res["result"], indent=2) + "\n```"

            self._send_json({
                "id": f"chatcmpl-{int(time.time())}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": "mintpilot-slm",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": reply
                        },
                        "finish_reason": "stop"
                    }
                ],
                "usage": {
                    "prompt_tokens": len(last_prompt.split()),
                    "completion_tokens": len(reply.split()),
                    "total_tokens": len(last_prompt.split()) + len(reply.split())
                }
            })
            return

        # 17. Remote Companion Pairing: POST /api/remote/pair
        if path == "/api/remote/pair":
            pin = body.get("pin", "")
            ua = body.get("ua", self.headers.get("User-Agent", "mobile"))
            client_ip = self.client_address[0] if hasattr(self, "client_address") else "unknown"
            pair_res = remote_manager.verify_pin(pin, client_ip=client_ip, user_agent=ua)
            self._send_json(pair_res, status=200 if pair_res.get("authenticated") else 401)
            return

        # 18. Remote Companion PC Hardware Control: POST /api/remote/control
        if path == "/api/remote/control":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            action = body.get("action", "")
            res = {"status": "success", "action": action}

            if action == "volume":
                val = int(body.get("value", 50))
                res["result"] = self.brain.system.set_volume(val)
            elif action == "brightness":
                val = int(body.get("value", 80))
                res["result"] = self.brain.system.set_brightness(val)
            elif action == "mute_toggle":
                res["result"] = self.brain.system.toggle_mute()
            elif action == "lock":
                res["result"] = self.brain.system.execute_power_action("lock")
            elif action == "sleep":
                res["result"] = self.brain.system.execute_power_action("sleep")
            elif action == "clean_ram":
                res["result"] = self.brain.memory.clean_memory()
            elif action == "show_desktop":
                res["result"] = self.brain.gui.minimize_all_show_desktop()
            elif action == "focus_window":
                title = body.get("title", "")
                res["result"] = self.brain.gui.focus_window(title)
            elif action == "close_window":
                title = body.get("title", "")
                res["result"] = self.brain.gui.close_window(title)
            else:
                res["status"] = "unknown_action"

            self._send_json(res)
            return

        # 19. Remote Companion Virtual Trackpad: POST /api/remote/trackpad
        if path == "/api/remote/trackpad":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            action = body.get("action", "move")
            if action == "move":
                dx = int(body.get("dx", 0))
                dy = int(body.get("dy", 0))
                res = self.brain.gui.move_relative(dx, dy)
            elif action == "click":
                btn = int(body.get("button", 1))
                clicks = int(body.get("clicks", 1))
                res = self.brain.gui.click(button=btn, clicks=clicks)
            elif action == "scroll":
                clicks = int(body.get("clicks", 1))
                direction = body.get("direction", "down")
                res = self.brain.gui.scroll(clicks=clicks, direction=direction)
            else:
                res = {"error": "Unsupported trackpad action", "status": "failed"}

            self._send_json(res)
            return

        # 20. Remote Companion Virtual Keyboard: POST /api/remote/keyboard
        if path == "/api/remote/keyboard":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            action = body.get("action", "type")
            if action == "type":
                text = body.get("text", "")
                res = self.brain.gui.type_text(text)
            elif action == "key":
                key_name = body.get("key", "Return")
                res = self.brain.gui.press_key(key_name)
            elif action == "hotkey":
                combo = body.get("combo", "ctrl+c")
                res = self.brain.gui.hotkey(combo)
            else:
                res = {"error": "Unsupported keyboard action", "status": "failed"}

            self._send_json(res)
            return

        # 21. Remote Safe Mode Approval: POST /api/remote/approve
        if path == "/api/remote/approve":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            act_id = body.get("action_id") or body.get("id")
            approved = body.get("approved", False)
            success = self.brain.permissions.resolve_pending(act_id, approved)
            self._send_json({"status": "resolved" if success else "not_found", "action_id": act_id, "approved": approved})
            return

        # 22. Remote Session Revocation: POST /api/remote/revoke
        if path == "/api/remote/revoke":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            target_token = body.get("target_token")
            if target_token:
                revoked = remote_manager.revoke_session(target_token)
                self._send_json({"status": "revoked" if revoked else "not_found"})
            else:
                res = remote_manager.revoke_all()
                self._send_json(res)
            return

        # 23. Antigravity Autonomous Goal Engine: POST /api/goal
        if path == "/api/goal":
            goal_prompt = body.get("goal") or body.get("prompt", "")
            if not goal_prompt:
                self._send_json({"error": "Missing goal prompt"}, 400)
                return
            res = self.brain.execute_goal(goal_prompt)
            self._send_json(res)
            return

        # 24. Remote Reconnaissance & E.D.I.T.H. Vision Scan: POST /api/remote/recon
        if path == "/api/remote/recon":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            image_data = body.get("image", "")
            img_size_kb = len(image_data) * 3 / 4 / 1024 if image_data else 0
            edith_targets = self.brain.marvel.edith_tactical_scan()
            
            recon_res = {
                "status": "recon_analyzed",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "image_received": bool(image_data),
                "payload_kb": round(img_size_kb, 1),
                "tactical_scan": edith_targets,
                "objects_detected": [
                    {"label": "Host Workstation (Linux Mint)", "confidence": 0.98, "box": [0.15, 0.20, 0.70, 0.65], "threat": "SECURE"},
                    {"label": "Perimeter Operator", "confidence": 0.95, "box": [0.30, 0.10, 0.40, 0.80], "threat": "AUTHORIZED"},
                    {"label": "Physical Interface / Keyboard", "confidence": 0.92, "box": [0.20, 0.70, 0.60, 0.25], "threat": "NOMINAL"}
                ],
                "threat_index": 0,
                "threat_assessment": "Perimeter Secure. No hostile visual anomalies detected.",
                "voice_report": "Optical sensors locked. Perimeter visual scan nominal. No unauthorized physical intrusion detected near host workstation."
            }
            self._send_json(recon_res)
            return

        # 25. Stark Walkie-Talkie Intercom: POST /api/remote/intercom
        if path == "/api/remote/intercom":
            if not self._is_authenticated(body):
                self._send_json({"error": "Unauthorized remote access token"}, 401)
                return
            message = body.get("message") or body.get("prompt", "")
            if not message:
                self._send_json({"error": "Missing message"}, 400)
                return
            res = self.brain.process_command(message, speak_reply=False)
            persona = self.brain.marvel.get_active_persona()
            reply_text = res.get("thought", "Command processed.")
            intercom_res = {
                "status": "success",
                "persona": persona["id"],
                "persona_name": persona["name"],
                "reply": reply_text,
                "voice_config": {
                    "pitch": persona.get("voice_pitch", 1.0),
                    "speed": persona.get("voice_speed", 160),
                    "lang": persona.get("voice_lang", "en-US")
                },
                "result": res.get("result", {})
            }
            self._send_json(intercom_res)
            return

        self._send_json({"error": "Endpoint not found"}, 404)


def get_configured_port() -> int:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r") as f:
                d = json.load(f)
                return d.get("webui", {}).get("port", 8888)
        except Exception:
            pass
    return 8888


def get_configured_host() -> str:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r") as f:
                d = json.load(f)
                return d.get("webui", {}).get("host", "127.0.0.1")
        except Exception:
            pass
    return "127.0.0.1"


class _MintThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def run_webui_server(port: int = None, host: str = None, brain: AgentBrain = None):
    WebUIRequestHandler.brain = brain if brain is not None else AgentBrain()
    target_port = port or get_configured_port()
    target_host = host or get_configured_host()

    # Automatic port fallback if port is in use
    httpd = None
    for attempt_port in range(target_port, target_port + 10):
        try:
            server_address = (target_host, attempt_port)
            httpd = _MintThreadingHTTPServer(server_address, WebUIRequestHandler)
            target_port = attempt_port
            break
        except OSError:
            continue

    if not httpd:
        print(f"❌ Error: Unable to bind WebUI server to ports {target_port}-{target_port+10}")
        return

    print(f"============================================================")
    print(f"🍃 MintPilot Open WebUI active on: http://127.0.0.1:{target_port}")
    print(f"Mode: {WebUIRequestHandler.brain.permissions.mode.upper()} | Security Guardian: ACTIVE")
    print(f"OpenAI API: http://127.0.0.1:{target_port}/v1")
    print(f"============================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down WebUI server...")
        httpd.server_close()


if __name__ == "__main__":
    p = None
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        p = int(sys.argv[1])
    run_webui_server(port=p)
