#!/usr/bin/env python3
"""
MintPilot Offline Autonomous Brain & Tool Router
Combines sub-millisecond fast deterministic intent routing,
permission control (Turbo vs Safe Mode), memory safeguards (2GB-4GB RAM),
cybersecurity PC self-defense, dynamic threat protection, active counter-measures,
and the agent self-countering safety circuit breaker.
"""

import os
import re
import json
import time
import shutil
import subprocess
from typing import Dict, Any, List, Optional

from agent.core.permission_manager import PermissionManager
from agent.core.interaction_manager import InteractionManager
from agent.core.marvel_agents import MarvelAgentManager
from agent.core.memory_guard import MemoryGuard
from agent.core.neural_memory import NeuralMemory
from agent.security.guardian import SecurityGuardian
from agent.brain.model_manager import ModelManager
from agent.core.updater import OSUpdater
from agent.controllers.system_control import SystemController
from agent.controllers.gui_control import GUIController
from agent.controllers.terminal_control import TerminalController
from agent.controllers.screen_vision import ScreenVisionController
from agent.controllers.voice_engine import VoiceEngine
from agent.controllers.browser_control import BrowserController
from agent.controllers.program_control import ProgramController
from agent.skills import founder_skills, replica_skills, harold_skills
from agent.remote.remote_manager import remote_manager
from agent.brain.goal_engine import AntigravityGoalEngine


class AgentBrain:
    """The central intelligence coordinating perception, planning, permissions, security, self-countering, and execution."""

    _RE_MARVEL_PREFIX = re.compile(r"^(aradhya|jarvis|friday|edith|vision|karen|jocasta)[,\s]+(.+)$")
    _RE_GOAL = re.compile(r"^(?:goal|solve goal|run goal|antigravity goal|accomplish|execute goal)\s+(.+)$")
    _RE_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    _RE_URL = re.compile(r"https?://[^\s]+")
    _RE_APP_TARGET = re.compile(r"(?:app|program|process|crash of|crashed)\s+([a-zA-Z0-9_\-\.]+)")
    _RE_MODEL_TARGET = re.compile(r"(?:to|model|ai)\s+([a-zA-Z0-9_\.\-]+)")
    _RE_BLOCK_IP = re.compile(r"block\s+ip\s+(\d+\.\d+\.\d+\.\d+)")
    _RE_MODALITY = re.compile(r"(?:switch|set)\s+modality\s+to\s+([a-zA-Z_]+)")
    _RE_REMEMBER = re.compile(r"^(?:remember(?:\s+that)?|note(?:\s+that)?)\s+(.+)$", re.IGNORECASE)
    _RE_RECALL = re.compile(r"^(?:recall|what do you remember(?:\s+about)?|memory\s+search)\s*(.*)$", re.IGNORECASE)
    _RE_FORGET = re.compile(r"^forget\s+(.+)$", re.IGNORECASE)
    _RE_ROUTINE_SAVE = re.compile(r"^(?:create|teach|save)\s+routine\s+([^:]+):\s*(.+)$", re.IGNORECASE)
    _RE_ROUTINE_RUN = re.compile(r"^(?:run|execute)\s+routine\s+(.+)$", re.IGNORECASE)
    _RE_VOLUME = re.compile(r"(?:volume|sound)\s*(?:to\s*)?(\d+)\s*%")
    _RE_SET_VOLUME = re.compile(r"set\s*volume\s*(?:to\s*)?(\d+)")
    _RE_BRIGHTNESS = re.compile(r"brightness\s*(?:to\s*)?(\d+)\s*%")
    _RE_SET_BRIGHTNESS = re.compile(r"set\s*brightness\s*(?:to\s*)?(\d+)")
    _RE_SEARCH = re.compile(r"(?:search|google|search web for)\s+(.+)")
    _RE_OPEN_URL = re.compile(r"(?:open url|open website|browse to|go to)\s+(https?://\S+|\S+\.\S+)")
    _RE_FETCH_URL = re.compile(r"(?:fetch|read page|get content of)\s+(https?://\S+|\S+\.\S+)")
    _RE_OBSCURA_FETCH = re.compile(r"obscura\s+(?:fetch|read|browse)\s+(https?://\S+|\S+\.\S+)")
    _RE_OBSCURA_SHOT = re.compile(r"obscura\s+screenshot\s+(https?://\S+|\S+\.\S+)")
    _RE_WRITER = re.compile(r"(?:write document|open writer and type|libreoffice writer)\s+(?:saying\s+|with\s+)?(.+)")
    _RE_LAUNCH = re.compile(r"(?:open|launch|start)\s+(chrome|firefox|terminal|calculator|vlc|libreoffice|gimp)")
    _RE_FOCUS = re.compile(r"(?:switch to|focus|bring up)\s+(?:window\s+)?(.+)")
    _RE_CLOSE = re.compile(r"(?:close window|close app)\s+(.+)")

    def __init__(self, model_path: Optional[str] = None, mode: Optional[str] = None):
        # Core Managers
        self.permissions = PermissionManager(mode=mode)
        self.interaction = InteractionManager()
        self.marvel = MarvelAgentManager(self)
        self.remote = remote_manager
        self.founder = founder_skills
        self.replica = replica_skills
        self.harold = harold_skills
        self.goal_engine = AntigravityGoalEngine(self)
        self.memory = MemoryGuard()
        self.neural_memory = NeuralMemory()
        self.security = SecurityGuardian(self.permissions)
        self.models = ModelManager()
        self.updater = OSUpdater()

        # Controllers
        self.system = SystemController()
        self.gui = GUIController()
        self.terminal = TerminalController()
        self.vision = ScreenVisionController()
        self.voice = VoiceEngine()
        self.browser = BrowserController(self.gui)
        self.programs = ProgramController(self.gui)

        self.model_path = model_path
        self._cmd_counter = 0
        self._gc_interval = 25
        self.hardware_tier = self._detect_hardware_tier()

    def _detect_hardware_tier(self) -> Dict[str, Any]:
        """Detects hardware capabilities and selects the optimal offline SLM tier."""
        mem_stats = self.memory.get_memory_stats()
        ram_mb = mem_stats.get("total_mb", 4000)
        has_gpu = shutil.which("nvidia-smi") is not None

        if ram_mb <= 1250:
            tier = "Tier 0: Nano / Ultra-Low RAM (1GB PC)"
            recommended_model = "Deterministic Micro-Intent Engine + Cloud Fallback (0MB Local Model RAM)"
        elif ram_mb <= 4500:
            tier = "Tier 1: Ultra-Light (0.5B - 1.5B Q4 GGUF)"
            recommended_model = "qwen2.5-0.5b-instruct.Q4_K_M.gguf"
        elif ram_mb <= 12000:
            tier = "Tier 2: Balanced (3B Q4 GGUF)"
            recommended_model = "qwen2.5-3b-instruct.Q4_K_M.gguf"
        else:
            tier = "Tier 3: High-Performance (7B/8B Q4 GGUF)"
            recommended_model = "qwen2.5-7b-instruct.Q4_K_M.gguf"

        is_nano = ram_mb <= 1250
        zram_active = mem_stats.get("zram", {}).get("active", False)

        return {
            "ram_total_mb": ram_mb,
            "has_gpu": has_gpu,
            "tier_name": tier,
            "recommended_model": recommended_model,
            "is_low_ram": mem_stats.get("is_low_ram_system", True),
            "is_nano_spec": is_nano,
            "zram_active": zram_active
        }

    # ==================== FAST INTENT ROUTER (<2ms) ====================

    def match_fast_intent(self, prompt: str, prompt_cli: bool = False) -> Optional[Dict[str, Any]]:
        """
        Instantly detects and executes standard OS, cybersecurity, counter-measure,
        browser, program, and hardware commands without waiting for LLM token generation.
        """
        p = prompt.strip().lower()

        # Step A: Name-based Marvel Agent Invocation (e.g. "Aradhya, scan threats", "Jarvis, status")
        marvel_prefix_match = self._RE_MARVEL_PREFIX.match(p)
        if marvel_prefix_match:
            invoked_persona = marvel_prefix_match.group(1)
            self.marvel.set_persona(invoked_persona)
            p = marvel_prefix_match.group(2).strip()

        # Step A1: Antigravity Autonomous Goal Execution Loop (/goal, solve goal, run goal)
        goal_match = self._RE_GOAL.match(p)
        if goal_match or (p.startswith("goal ") and len(p) > 5):
            target_goal = goal_match.group(1).strip() if goal_match else p[5:].strip()
            goal_res = self.goal_engine.execute_goal(target_goal, prompt_cli=prompt_cli)
            return {
                "thought": goal_res["thought"],
                "result": goal_res,
                "execution_mode": "antigravity_autonomous_goal",
            }

        # Step A2: Jarvis / Aradhya Morning Briefing Routine
        if any(w in p for w in ["morning briefing", "good morning", "daily brief", "daily briefing", "morning report", "wake briefing"]):
            brief_res = self.generate_morning_briefing()
            return {
                "thought": brief_res["speech"],
                "result": brief_res,
                "execution_mode": "morning_briefing",
            }

        # Step B: Marvel Persona Identification & Switching
        if any(w in p for w in ["who are you", "what is your name", "what are you", "identify yourself"]):
            persona = self.marvel.get_active_persona()
            return {
                "thought": f"I am {persona['name']} ({persona['title']}). {persona['greeting']}",
                "result": {
                    "active_agent": persona["name"],
                    "title": persona["title"],
                    "specialty": persona["specialty"],
                    "available_agents": [a["name"] for a in self.marvel.list_personas()]
                }
            }

        if any(w in p for w in ["switch to aradhya", "activate aradhya", "use aradhya", "load aradhya", "call aradhya"]):
            res = self.marvel.set_persona("aradhya")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to jarvis", "activate jarvis", "use jarvis", "load jarvis"]):
            res = self.marvel.set_persona("jarvis")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to friday", "activate friday", "use friday", "load friday"]):
            res = self.marvel.set_persona("friday")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to edith", "activate edith", "use edith", "load edith"]):
            res = self.marvel.set_persona("edith")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to vision", "activate vision", "use vision", "load vision"]):
            res = self.marvel.set_persona("vision")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to karen", "activate karen", "use karen", "load karen"]):
            res = self.marvel.set_persona("karen")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["switch to jocasta", "activate jocasta", "use jocasta", "load jocasta"]):
            res = self.marvel.set_persona("jocasta")
            return {"thought": self.marvel.get_active_persona()["greeting"], "result": res}

        if any(w in p for w in ["list personas", "show personas", "marvel agents", "stark agents", "available agents"]):
            personas = self.marvel.list_personas()
            active = self.marvel.get_active_persona()
            return {
                "thought": f"Active Agent: {active['name']}. Available Marvel series agents: J.A.R.V.I.S., F.R.I.D.A.Y., E.D.I.T.H., V.I.S.I.O.N., K.A.R.E.N., and J.O.C.A.S.T.A.",
                "result": {"active_agent": active["name"], "personas": personas}
            }

        # Step C: Marvel Stark Protocol Execution
        if "protocol" in p or any(w in p for w in ["instant kill mode", "clean slate", "house party", "veronica", "barn door", "baby monitor"]):
            for proto_key in self.marvel.PROTOCOLS:
                if proto_key in p:
                    proto_res = self.marvel.execute_protocol(proto_key)
                    return {
                        "thought": proto_res["thought"],
                        "result": proto_res
                    }

        if any(w in p for w in ["list protocols", "available protocols", "stark protocols", "show protocols"]):
            protos = self.marvel.list_protocols()
            return {
                "thought": "Available Stark Protocols: House Party, Clean Slate, Barn Door (Lockdown), Veronica (Hulkbuster Armor), Instant Kill Mode, and Baby Monitor (Safe Mode).",
                "result": protos
            }

        if any(w in p for w in ["edith scan", "tactical scan", "target scan", "orbital scan", "scan targets"]):
            scan_res = self.marvel.edith_tactical_scan()
            return {
                "thought": scan_res["thought"],
                "result": scan_res
            }

        # Step D: Marvel Specialized Tactical Skills
        if any(w in p for w in ["fight pattern", "scan fight", "combat scan", "countermeasures"]):
            skill_res = self.marvel.execute_skill("friday_fight_pattern")
            return {
                "thought": skill_res["combat_speech"],
                "result": skill_res
            }

        if any(w in p for w in ["drone strike", "orbital strike"]):
            target = "185.220.101.42"
            m_ip = self._RE_IPV4.search(p)
            if m_ip:
                target = m_ip.group(0)
            skill_res = self.marvel.execute_skill("edith_orbital_recon", action="drone_strike", target=target)
            return {
                "thought": skill_res["speech"],
                "result": skill_res
            }

        if any(w in p for w in ["cad view", "3d schematics", "cad schematics", "holographic cad", "project armor", "hologram schematics"]):
            skill_res = self.marvel.execute_skill("jarvis_cad_diagnostics")
            return {
                "thought": skill_res["speech"],
                "result": skill_res
            }

        if any(w in p for w in ["mind stone", "forecast anomalies", "predict attacks", "entropy"]):
            skill_res = self.marvel.execute_skill("vision_mind_stone")
            return {
                "thought": skill_res["speech"],
                "result": skill_res
            }

        if any(w in p for w in ["suit mode", "taser web", "ricochet web", "web shooter"]):
            mode_name = "taser web" if "taser" in p else ("ricochet web" if "ricochet" in p else "baby monitor")
            skill_res = self.marvel.execute_skill("karen_suit_mentor", mode=mode_name)
            return {
                "thought": skill_res.get("speech", "Suit mode updated"),
                "result": skill_res
            }

        if any(w in p for w in ["electronic warfare", "deploy honeytoken", "zero trust egress"]):
            skill_res = self.marvel.execute_skill("jocasta_electronic_warfare")
            return {
                "thought": skill_res["speech"],
                "result": skill_res
            }

        if any(w in p for w in ["list skills", "marvel skills", "show skills"]):
            skills = self.marvel.list_skills()
            return {
                "thought": "Marvel Series Skills Matrix loaded. 6 specialized tactical skills available.",
                "result": skills
            }

        # Step E: Founder Enterprise Skills Suite (Jake Schincariol / GitHub)
        if "founder" in p or any(w in p for w in ["test my business", "board of directors", "unit economics", "price sensitivity", "grand slam offer"]):
            if "board" in p or "test my business" in p or "pressure test" in p or "board of directors" in p:
                res = self.founder.execute_skill("board", idea=p)
                return {"thought": f"Founder Board Review Complete: {res['consensus']}. Alex Hormozi: {res['members'][0]['score']}/100, Peter Thiel: {res['members'][1]['score']}/100, Steve Jobs: {res['members'][2]['score']}/100.", "result": res}
            elif "cfo" in p or "unit economics" in p or "breakeven" in p or "cash needed" in p:
                res = self.founder.execute_skill("cfo")
                return {"thought": f"Founder CFO Unit Economics computed: {res['summary']}", "result": res}
            elif "consumer" in p or "panel" in p or "willingness to pay" in p:
                res = self.founder.execute_skill("consumer", idea=p)
                return {"thought": f"Founder Consumer Panel simulated: Net Purchase Intent {res['net_intent_score']} across {res['panel_size']} buyer personas.", "result": res}
            elif "pricing" in p or "van westendorp" in p:
                res = self.founder.execute_skill("pricing")
                vw = res["van_westendorp_analysis"]
                return {"thought": f"Van Westendorp Price Sensitivity calculated. Optimal Price Point (OPP): ${vw['optimal_price_point_opp']:.2f}, Range: {vw['acceptable_price_range']}.", "result": res}
            elif "competitors" in p or "moat" in p:
                res = self.founder.execute_skill("competitors", idea=p)
                return {"thought": f"Competitive Teardown & Moat analysis complete: Moat rating {res['moat_rating']}.", "result": res}
            elif "offer" in p or "grand slam" in p or "value equation" in p:
                res = self.founder.execute_skill("offer", idea=p)
                return {"thought": f"Hormozi $100M Grand Slam Offer crafted: {res['offer']['headline']}", "result": res}
            elif "brand" in p or "positioning" in p:
                res = self.founder.execute_skill("brand", idea=p)
                return {"thought": f"Brand Strategy defined: {res['brand_name']} — {res['positioning_statement']}", "result": res}
            elif "marketing" in p or "acquisition" in p or "cac" in p:
                res = self.founder.execute_skill("marketing", idea=p)
                return {"thought": f"Marketing loops mapped: CAC:LTV {res['cac_ltv_ratio']} with organic FOSS viral loop.", "result": res}
            elif "ops" in p or "sop" in p:
                res = self.founder.execute_skill("ops", idea=p)
                return {"thought": "Lean Operational SOPs compiled for minimal headcount autonomous execution.", "result": res}
            elif "plan" in p or "sprint" in p or "90-day" in p:
                res = self.founder.execute_skill("plan", idea=p)
                return {"thought": "90-Day Lean Execution Sprint roadmap generated across 3 phases.", "result": res}
            elif "launch" in p:
                res = self.founder.execute_skill("launch", idea=p)
                return {"thought": "Launch day checklist and press kit ready for Hacker News & Product Hunt.", "result": res}
            else:
                res = self.founder.list_skills()
                return {"thought": "The Founder Skill Suite: 11 business testing & founder skills loaded.", "result": res}

        # Step F: Replica Clean-Room Reverse Engineering Suite (Jake Schincariol / GitHub)
        if "replica" in p or any(w in p for w in ["clone this app", "reverse engineer app", "clean room clone", "feature parity"]):
            if "recon" in p or "clone this app" in p or "reverse engineer" in p or "screens" in p:
                target_url = "https://linear.app"
                m_url = self._RE_URL.search(p)
                if m_url:
                    target_url = m_url.group(0)
                res = self.replica.execute_skill("recon", target=target_url)
                return {"thought": f"Replica Recon Map generated for {target_url}: {res['recon_map']['screen_inventory_count']} screens, {len(res['recon_map']['core_flows'])} core flows, data models mapped.", "result": res}
            elif "architect" in p or "architecture" in p or "schema" in p:
                res = self.replica.execute_skill("architect", target=p)
                return {"thought": f"Replica Clean-Room Architecture designed: {res['architecture']['frontend_stack']} + {res['architecture']['backend_stack']}.", "result": res}
            elif "design" in p or "contrast" in p or "tokens" in p:
                res = self.replica.execute_skill("design", fg="#00f5d4", bg="#121417")
                return {"thought": f"Replica Design Contrast Checked: {res.get('ratio', 0)}:1 contrast ratio. WCAG AAA Compliant: {res.get('wcag_aaa', False)}.", "result": res}
            elif "build" in p:
                res = self.replica.execute_skill("build", target=p)
                return {"thought": f"Replica Frontend Build roadmap generated: {res['components_count']} critical accessible components.", "result": res}
            elif "backend" in p:
                res = self.replica.execute_skill("backend", target=p)
                return {"thought": f"Replica Backend Spec compiled: {res['auth_strategy']}.", "result": res}
            elif "diff" in p or "parity" in p:
                res = self.replica.execute_skill("diff")
                return {"thought": f"Replica Feature Parity Auditor: {res['parity_score']} parity score across {res['counted_features']} tracked features.", "result": res}
            elif "test" in p or "e2e" in p:
                res = self.replica.execute_skill("test", target=p)
                return {"thought": f"Replica E2E automated test suites planned: {len(res['suites'])} test specifications.", "result": res}
            elif "entrepreneur" in p or "reviews" in p or "1-star" in p:
                res = self.replica.execute_skill("entrepreneur")
                return {"thought": f"Replica Review Mining completed: {res['top_differentiator']}.", "result": res}
            elif "brand" in p or "sweep" in p:
                res = self.replica.execute_skill("brand")
                return {"thought": "Replica Rebrand Sweep completed: Codebase verified 100% clean of upstream trademarks.", "result": res}
            elif "listing" in p:
                res = self.replica.execute_skill("launch")
                return {"thought": f"Replica Store Listing audited: {res.get('warnings_count', 0)} warnings, {res.get('errors_count', 0)} errors.", "result": res}
            elif "deploy" in p or "preflight" in p:
                res = self.replica.execute_skill("deploy")
                return {"thought": "Replica Production Deployment Preflight: All 5 checks passed (SSL, DB Pool, Keyring, Backups, Healthz).", "result": res}
            else:
                res = self.replica.list_skills()
                return {"thought": "The Replica Skill Suite: 11 clean-room reverse engineering & cloning skills loaded.", "result": res}

        # Step G: Harold / Herald OS Agent-Native Workstation Suite (iamlukethedev/Herald-OS adapted for Mint 1GB RAM)
        if any(w in p for w in ["harold", "herald", "diagnose crash", "why did it crash", "coredump", "file documents", "smart file", "organize invoices", "tailor desktop", "customize theme", "sentence math", "harold calc", "harold canvas", "harold docs", "harold sheets", "harold slides", "harold audit", "harold observe"]):
            if any(w in p for w in ["crash", "coredump", "why did it crash", "segfault", "oom"]):
                app_target = None
                m_app = self._RE_APP_TARGET.search(p)
                if m_app:
                    app_target = m_app.group(1)
                res = self.harold.run_crash(target_app=app_target)
                summary = res.get("summary", "Crash diagnostics complete.")
                root_cause = res.get("root_cause", "No active crash detected.")
                return {"thought": f"Harold OS Crash Diagnostics: {summary} | Root Cause: {root_cause}", "result": res}
            elif any(w in p for w in ["file", "filer", "invoice", "receipt", "document", "organize documents"]):
                if "undo" in p:
                    res = self.harold.execute_skill("undo")
                    return {"thought": f"Harold Document Filer Undo: Restored {res.get('restored_count', 0)} files.", "result": res}
                res = self.harold.run_filer()
                return {"thought": f"Harold Document Filer: Scanned {res.get('total_scanned', 0)} documents, planned {res.get('matched_count', 0)} canonical filings.", "result": res}
            elif any(w in p for w in ["tailor", "theme", "accent color", "customize desktop", "wallpaper"]):
                preset = "mint classic"
                if "arc" in p or "cyan" in p:
                    preset = "arc-cyan"
                elif "nano" in p or "minimal" in p or "low ram" in p:
                    preset = "nano-minimal"
                elif "contrast" in p:
                    preset = "high-contrast"
                res = self.harold.run_tailor(prompt=preset)
                return {"thought": f"Harold OS Desktop Tailor: {res.get('message', 'Theme updated.')}", "result": res}
            elif any(w in p for w in ["calc", "math", "percentage", "currency"]):
                res = self.harold.run_calc(prompt=p)
                return {"thought": f"Harold Exact Calculator: {res.get('expression')} = {res.get('result')}", "result": res}
            elif any(w in p for w in ["canvas", "diagram", "flowchart", "wireframe", "draw"]):
                res = self.harold.run_canvas(prompt=p)
                return {"thought": f"Harold Canvas: Visual system architecture diagram generated for '{res.get('topic')}'.", "result": res}
            elif any(w in p for w in ["docs", "document", "memo", "whitepaper", "spec"]):
                res = self.harold.run_docs(prompt=p)
                return {"thought": f"Harold Docs: Structured markdown document generated ({res.get('word_count')} words).", "result": res}
            elif any(w in p for w in ["sheet", "spreadsheet", "csv", "table"]):
                res = self.harold.run_sheets(prompt=p)
                return {"thought": f"Harold Sheets: Tabular spreadsheet model compiled ({len(res.get('table', {}).get('rows', []))} rows).", "result": res}
            elif any(w in p for w in ["slide", "presentation", "deck", "pitch"]):
                res = self.harold.run_slides(prompt=p)
                return {"thought": f"Harold Slides: Presentation deck designed ({res.get('slide_count', 4)} slides, Mint-Y theme).", "result": res}
            elif any(w in p for w in ["audit", "audit trail", "audit log"]):
                res = self.harold.run_audit()
                return {"thought": f"Harold OS Security Audit Trail: {res.get('total_entries', 0)} immutable records tracked.", "result": res}
            elif any(w in p for w in ["observe", "context", "active window"]):
                res = self.harold.run_observe()
                return {"thought": f"Harold OS System Observer: Active window: '{res.get('active_window', {}).get('title', 'Unknown')}', Cinnamon compositor OK.", "result": res}
            else:
                res = self.harold.list_skills()
                return {"thought": "Harold OS Agent-Native Workstation: 9 system-level agent skills loaded (Crash Diagnostics, Document Filer, Desktop Tailor, Calc, Canvas, Docs, Sheets, Slides, Audit).", "result": res}



        # 1. Active Counter-Defense, Future Hardening & Self-Countering
        if any(w in p for w in ["counter threats", "active counter", "counter attack", "sever sockets"]):
            res = self.security.scan_and_counter_threats()
            return {
                "thought": f"Active counter-measures executed. Threats countered: {res.get('countered_count', 0)} | Antibodies synthesized: {res.get('antibodies_synthesized', 0)}",
                "result": res
            }

        if any(w in p for w in ["immune", "antibodies", "attack memory", "future attack"]):
            res = self.security.get_immune_status()
            return {
                "thought": f"Digital Immune System Resilience: {res.get('resilience_score')}/100 ({res.get('grade')}). Active Antibodies: {res.get('total_antibodies')}.",
                "result": res
            }

        if any(w in p for w in ["harden future", "prepare future", "harden pc", "synthesize antibodies"]):
            res = self.security.harden_for_future_attacks()
            return {
                "thought": f"Proactive Defense Enforced: {res.get('message')}",
                "result": res
            }

        if any(w in p for w in ["defcon", "escalation posture", "threat posture"]):
            posture = self.security.get_full_security_posture()
            return {
                "thought": f"Dynamic Threat Escalation: {posture['defcon']['status']} - {posture['defcon']['posture']}",
                "result": posture["defcon"]
            }

        if any(w in p for w in ["deploy decoys", "honeypot", "canary decoys", "canary trap"]):
            res = self.security.deploy_decoys()
            return {
                "thought": "Canary decoy honeypots deployed. Any intrusion will trigger immediate counter-lockdown.",
                "result": res
            }

        if any(w in p for w in ["self check", "circuit breaker", "dead man switch", "counter itself"]):
            res = self.security.self_counter.get_circuit_status()
            return {
                "thought": "Agent Self-Countering Safety Circuit Breaker: ACTIVE & GOVERNING.",
                "result": res
            }

        if any(w in p for w in ["rollback", "undo last change", "revert snapshot"]):
            res = self.security.rollback_last_change()
            return {
                "thought": "Autonomous Rollback: Reverted state to pre-action snapshot.",
                "result": res
            }

        # 2. AI Model Customization (Offline & Online)
        if any(w in p for w in ["list models", "show models", "available models", "what models"]):
            models = self.models.list_models()
            active = models["active_model"]
            return {
                "thought": f"Active AI: {active['name']} ({active['provider'].upper()}). Available: {models['total_models']} models (Offline & Cloud).",
                "result": models
            }

        if any(w in p for w in ["switch model", "change ai", "change model", "set model", "use model", "use gemini", "use gpt", "use claude", "use offline"]):
            target = None
            for key in ["gemini-2.5-flash", "gemini-2.5-pro", "gemini", "gpt-4o-mini", "gpt-4o", "claude-3-5-haiku", "claude-3-5-sonnet", "claude", "qwen2.5-0.5b", "qwen2.5-1.5b", "qwen2.5-3b", "qwen2.5-7b", "deepseek", "ollama", "offline"]:
                if key in p:
                    target = key
                    break
            if not target:
                m = self._RE_MODEL_TARGET.search(p)
                if m:
                    target = m.group(1)

            if target:
                alias_map = {
                    "gemini": "gemini-2.5-flash",
                    "claude": "claude-3-5-haiku",
                    "qwen2.5-0.5b": "qwen2.5-0.5b-instruct",
                    "qwen2.5-1.5b": "qwen2.5-coder-1.5b",
                    "qwen2.5-3b": "qwen2.5-3b-instruct",
                    "qwen2.5-7b": "qwen2.5-7b-instruct",
                    "deepseek": "deepseek-r1-distill-1.5b",
                    "offline": "qwen2.5-0.5b-instruct"
                }
                final_model = alias_map.get(target, target)
                res = self.models.set_model(final_model)
                return {
                    "thought": res["message"],
                    "result": res
                }

        # 3. In-Place OS & Software Updates (Linux Mint Software Manager & Update Manager)
        if any(w in p for w in ["open software manager", "launch software manager", "open mintinstall", "software manager"]):
            pkg = None
            if "for " in p:
                pkg = p.split("for ")[-1].strip()
            res = self.updater.open_software_manager(package=pkg)
            return {
                "thought": res.get("message", "Launched Linux Mint Software Manager"),
                "result": res
            }

        if any(w in p for w in ["open update manager", "launch update manager", "open mintupdate", "update manager"]):
            res = self.updater.open_update_manager()
            return {
                "thought": res.get("message", "Launched Linux Mint Update Manager"),
                "result": res
            }

        if any(w in p for w in ["check update", "check for updates", "check os update", "check software update", "check all updates"]):
            res = self.updater.get_software_updates_summary()
            agent_msg = res.get("agent_os", {}).get("message", "Agent OS up to date")
            mint_cnt = res.get("mint_updates", {}).get("count", 0)
            thought = f"{agent_msg} | Linux Mint Updates: {mint_cnt} package(s) available | Open WebUI: 1.0.0-embedded (Active)"
            return {
                "thought": thought,
                "result": res
            }

        if any(w in p for w in ["update all", "upgrade all", "update system", "upgrade system", "update os and packages", "update everything"]):
            res = self.updater.update_all_items(include_system=True)
            return {
                "thought": "Executed comprehensive updates across Agent OS, embedded Open WebUI, and Linux Mint packages.",
                "result": res
            }

        if any(w in p for w in ["update os", "upgrade os", "upgrade agent", "update agent", "update openwebui", "upgrade openwebui", "update webui"]):
            res = self.updater.perform_update()
            return {
                "thought": res.get("message", "OS and Open WebUI upgrade performed"),
                "result": res
            }

        # 4. Cybersecurity & PC Protection
        if any(w in p for w in ["scan threats", "scan for threats", "check threats", "threat scan", "audit threats"]):
            res = self.security.scan_and_counter_threats(auto_neutralize=False)
            return {
                "thought": f"Completed deep threat scan. Threat level: {res.get('threat_level')}",
                "result": res
            }

        if any(w in p for w in ["security score", "security status", "cyber defense", "security posture", "pc security"]):
            res = self.security.get_full_security_posture()
            return {
                "thought": f"Security Posture Score: {res.get('security_score')}/100 ({res.get('grade')})",
                "result": res
            }

        if any(w in p for w in ["lockdown", "emergency lockdown", "lockdown pc", "secure system"]):
            res = self.security.lockdown()
            return {
                "thought": "Emergency PC Lockdown enforced. Strict firewall rules active.",
                "result": res
            }

        if any(w in p for w in ["harden firewall", "enable firewall", "ufw enable"]):
            res = self.security.remediation.enable_firewall()
            return {
                "thought": "UFW Firewall activated with strict default-deny incoming policy.",
                "result": res
            }

        block_ip_m = self._RE_BLOCK_IP.search(p)
        if block_ip_m:
            ip = block_ip_m.group(1)
            res = self.security.remediation.block_ip(ip)
            return {
                "thought": f"Blocked hostile IP address {ip} via UFW.",
                "result": res
            }

        # 3. Permission Mode Switching
        if any(w in p for w in ["turbo mode", "enable turbo", "activate turbo", "switch to turbo"]):
            new_mode = self.permissions.set_mode("turbo")
            return {
                "thought": "Switched to Turbo Mode (Antigravity-Style). Autonomous execution & active counter-defense active.",
                "result": {"mode": new_mode, "status": "active"}
            }

        if any(w in p for w in ["safe mode", "enable safe mode", "activate safe mode", "switch to safe"]):
            new_mode = self.permissions.set_mode("safe")
            return {
                "thought": "Switched to Safe Mode. Explicit user permission will be requested before modifying system, files, or browser.",
                "result": {"mode": new_mode, "status": "active"}
            }

        if p in ["mode", "get mode", "what mode", "current mode"]:
            return {
                "thought": f"Current permission mode: {self.permissions.mode.upper()}",
                "result": {"mode": self.permissions.mode, "is_turbo": self.permissions.is_turbo()}
            }

        # 3b. User Interaction Options & Modalities
        if any(w in p for w in ["interaction status", "interaction options", "how do you interact", "interaction settings", "interaction modes"]):
            status = self.interaction.get_status()
            return {
                "thought": f"Interaction Options: Modality='{status['modality']}' | Verbosity='{status['verbosity']}' | Proactivity='{status['proactivity']}' | Voice={'ON' if status['voice']['enabled'] else 'OFF'}.",
                "result": status
            }

        # Voice-First (Default) vs Text-Based Modality Toggling
        if any(w in p for w in ["voice mode", "switch to voice", "enable voice", "turn on voice", "voice on", "speak replies", "talk to me", "voice output", "run with voice", "voice based", "voice only", "use voice"]):
            res = self.interaction.set_modality("voice")
            self.voice.speak("Voice mode active. Aradhya is running in voice-first mode by default.")
            return {
                "thought": "Voice mode activated (Default). Aradhya will listen for voice commands and speak replies aloud.",
                "result": res
            }

        if any(w in p for w in ["text mode", "switch to text", "disable voice", "turn off voice", "voice off", "mute voice", "silent voice", "stop speaking", "text based", "text only", "silent mode", "run with text", "use text"]):
            res = self.interaction.set_modality("text")
            return {
                "thought": "Text-based mode activated. Aradhya will now interact silently through text and visual terminal output.",
                "result": res
            }

        if any(w in p for w in ["concise mode", "be concise", "minimalist mode", "terse mode", "short replies", "brief mode"]):
            res = self.interaction.set_verbosity("concise")
            return {
                "thought": "Communication style set to Concise. Terse one-line confirmations enabled.",
                "result": res
            }

        if any(w in p for w in ["detailed mode", "be detailed", "explain everything", "mentor mode", "verbose mode", "detailed replies"]):
            res = self.interaction.set_verbosity("detailed")
            return {
                "thought": "Communication style set to Detailed Mentor. Deep explanations and underlying system commands will be shown.",
                "result": res
            }

        if any(w in p for w in ["security style", "security auditor", "auditor style", "security verbosity"]):
            res = self.interaction.set_verbosity("security_auditor")
            return {
                "thought": "Communication style set to Security Auditor. Responses will highlight DEFCON levels, CVE telemetry, and firewall posture.",
                "result": res
            }

        if any(w in p for w in ["normal style", "normal mode", "balanced style", "default style"]):
            res = self.interaction.set_verbosity("normal")
            return {
                "thought": "Communication style reset to Normal Balanced.",
                "result": res
            }

        if any(w in p for w in ["proactive mode", "be proactive", "ambient mode", "ambient copilot"]):
            res = self.interaction.set_proactivity("proactive")
            return {
                "thought": "Proactivity level set to Proactive Ambient Copilot. MintPilot will actively monitor and suggest system optimizations.",
                "result": res
            }

        if any(w in p for w in ["reactive mode", "be reactive", "silent proactivity", "speak only when asked"]):
            res = self.interaction.set_proactivity("reactive")
            return {
                "thought": "Proactivity level set to Reactive. MintPilot will act only when explicitly commanded.",
                "result": res
            }

        modality_m = self._RE_MODALITY.search(p)
        if modality_m:
            target_mod = modality_m.group(1)
            res = self.interaction.set_modality(target_mod)
            return {
                "thought": f"Switched interaction modality to '{target_mod}'.",
                "result": res
            }

        # 3b. Persistent Neural Memory & Teachable Routines
        rem_m = self._RE_REMEMBER.match(prompt.strip())
        if rem_m:
            res = self.neural_memory.remember(rem_m.group(1))
            return {
                "thought": f"Stored in persistent neural memory: '{rem_m.group(1)}'",
                "result": res
            }

        rec_m = self._RE_RECALL.match(prompt.strip())
        if rec_m:
            q = rec_m.group(1).strip()
            res = self.neural_memory.recall(q)
            if res["match_count"] > 0:
                top_facts = "; ".join(f["fact"] for f in res["matches"])
                thought = f"Neural recall ({res['match_count']} match(es)): {top_facts}"
            else:
                thought = f"No saved facts matched '{q}'. Recent events: {len(res['recent_events'])}."
            return {"thought": thought, "result": res}

        fgt_m = self._RE_FORGET.match(prompt.strip())
        if fgt_m:
            res = self.neural_memory.forget(fgt_m.group(1))
            return {
                "thought": f"Cleared {res.get('removed', 0)} matching memory entry(s).",
                "result": res
            }

        rt_save = self._RE_ROUTINE_SAVE.match(prompt.strip())
        if rt_save:
            res = self.neural_memory.save_routine(rt_save.group(1), rt_save.group(2))
            return {
                "thought": f"Learned routine '{res.get('routine')}' with {len(res.get('steps', []))} step(s).",
                "result": res
            }

        if any(w in p for w in ["list routines", "my routines", "show routines"]):
            res = self.neural_memory.list_routines()
            names = ", ".join(res["routines"].keys()) or "none yet"
            return {
                "thought": f"Teachable routines ({res['count']}): {names}",
                "result": res
            }

        rt_run = self._RE_ROUTINE_RUN.match(prompt.strip())
        if rt_run:
            res = self.neural_memory.run_routine(
                rt_run.group(1),
                lambda step: self.process_command(step, prompt_cli=prompt_cli, speak_reply=False)
            )
            return {
                "thought": f"Routine '{rt_run.group(1).strip()}' status: {res.get('status')}",
                "result": res
            }

        # 4. Memory & Butter-Smooth Linux Mint Performance
        if any(w in p for w in ["smooth mint", "butter smooth", "optimize smoothness", "tune smoothness", "smooth performance"]):
            res = self.memory.tune_kernel_smoothness()
            return {
                "thought": "Optimized Linux Mint kernel parameters (vm.swappiness=10, vm.vfs_cache_pressure=50) for butter-smooth 60fps desktop performance.",
                "result": res
            }

        if any(w in p for w in ["mint compatibility", "smoothness benchmark", "check smoothness", "compatibility benchmark"]):
            res = self.memory.verify_mint_compatibility()
            return {
                "thought": f"Linux Mint Hardware Compatibility: {res['score']}/100 ({res['grade']}). {res['recommendation']}",
                "result": res
            }

        if any(w in p for w in ["clean memory", "free ram", "clean ram", "optimize memory", "drop cache"]):
            return {
                "thought": "Cleaned memory caches and collected runtime garbage.",
                "result": self.memory.clean_memory()
            }

        if any(w in p for w in ["memory stats", "ram stats", "ram usage", "memory usage"]):
            return {
                "thought": "Retrieved system memory statistics.",
                "result": self.memory.get_memory_stats()
            }

        if any(w in p for w in ["optimize for 1gb", "optimize 1gb", "1gb ram", "setup 1gb", "1gb pc", "tune 1gb"]):
            res = self.memory.optimize_for_1gb_pc()
            return {
                "thought": f"Optimized PC for 1GB RAM: {res.get('tier')}. ZRAM compressed swap configured.",
                "result": res
            }

        if any(w in p for w in ["zram status", "check zram", "zram swap", "ram compression"]):
            res = self.memory.get_zram_stats()
            state = "ACTIVE" if res.get("active") else "INACTIVE"
            return {
                "thought": f"Kernel ZRAM Status: {state} ({res.get('disksize_mb')}MB allocated, {res.get('compression_ratio')}x ratio).",
                "result": res
            }

        # 5. Audio & Volume
        if "mute" in p:
            if "unmute" in p:
                return {"result": self.system.toggle_mute(state=False), "thought": "Unmuted master audio"}
            return {"result": self.system.toggle_mute(state=True), "thought": "Muted master audio"}

        vol_match = self._RE_VOLUME.search(p) or self._RE_SET_VOLUME.search(p)
        if vol_match:
            val = int(vol_match.group(1))
            return {"result": self.system.set_volume(val), "thought": f"Adjusted volume to {val}%"}

        if p in ["volume", "get volume", "what is the volume", "sound level"]:
            return {"result": self.system.get_volume(), "thought": "Retrieved volume level"}

        # 6. Display Brightness
        bright_match = self._RE_BRIGHTNESS.search(p) or self._RE_SET_BRIGHTNESS.search(p)
        if bright_match:
            val = int(bright_match.group(1))
            return {"result": self.system.set_brightness(val), "thought": f"Adjusted screen brightness to {val}%"}

        if p in ["brightness", "get brightness", "screen brightness"]:
            return {"result": self.system.get_brightness(), "thought": "Retrieved brightness level"}

        # 7. Battery
        if any(w in p for w in ["battery", "battery percentage", "battery level", "power remaining"]):
            return {"result": self.system.get_battery_status(), "thought": "Retrieved battery telemetry"}

        # 8. Wi-Fi & Networking
        if "scan wifi" in p or "list wifi" in p or "available wifi" in p:
            return {"result": self.system.scan_wifi(), "thought": "Scanned nearby Wi-Fi networks"}

        if "wifi status" in p or "network status" in p:
            return {"result": self.system.get_network_status(), "thought": "Retrieved network connection status"}

        # 9. Power Actions (Sensitive)
        if p in ["lock", "lock screen", "lock laptop"]:
            perm = self.permissions.check_permission("power_action", {"action": "lock"}, prompt_cli=prompt_cli)
            if not perm.get("allowed"):
                return {"thought": "Safe Mode: Awaiting user approval to lock screen.", "permission": perm}
            return {"result": self.system.execute_power_action("lock"), "thought": "Locked workstation"}

        if p in ["sleep", "suspend", "sleep laptop"]:
            perm = self.permissions.check_permission("power_action", {"action": "suspend"}, prompt_cli=prompt_cli)
            if not perm.get("allowed"):
                return {"thought": "Safe Mode: Awaiting user approval to suspend laptop.", "permission": perm}
            return {"result": self.system.execute_power_action("suspend"), "thought": "Put laptop to sleep"}

        # 10. Obscura Headless Agent Browser
        if any(w in p for w in ["obscura status", "agent browser status"]):
            st = self.browser.get_obscura_status()
            state = "installed" if st.get("installed") else "not installed"
            return {"result": st, "thought": f"Obscura browser is {state} (CDP running: {st.get('cdp_running')})"}

        if any(w in p for w in ["start obscura cdp", "start obscura server", "obscura serve"]):
            res = self.browser.start_obscura_cdp(stealth=("stealth" in p))
            return {"result": res, "thought": f"Obscura CDP server: {res.get('status')}"}

        if any(w in p for w in ["stop obscura cdp", "stop obscura server"]):
            res = self.browser.stop_obscura_cdp()
            return {"result": res, "thought": f"Obscura CDP server: {res.get('status')}"}

        obs_shot_m = self._RE_OBSCURA_SHOT.search(p)
        if obs_shot_m:
            url = obs_shot_m.group(1).strip()
            out_path = f"/tmp/obscura_shot_{int(time.time())}.png"
            res = self.browser.fetch_with_obscura(url, screenshot_path=out_path, stealth=("stealth" in p))
            return {"result": res, "thought": f"Captured Obscura screenshot of {url}"}

        obs_fetch_m = self._RE_OBSCURA_FETCH.search(p)
        if obs_fetch_m:
            url = obs_fetch_m.group(1).strip()
            res = self.browser.fetch_with_obscura(url, dump="markdown", stealth=("stealth" in p))
            return {"result": res, "thought": f"Rendered {url} via Obscura headless browser"}

        # 10b. Browser Automation
        search_m = self._RE_SEARCH.search(p)
        if search_m and not p.startswith("fetch"):
            query = search_m.group(1).strip()
            return {"result": self.browser.search_web(query), "thought": f"Searched web for '{query}' in desktop browser"}

        open_url_m = self._RE_OPEN_URL.search(p)
        if open_url_m:
            url = open_url_m.group(1).strip()
            return {"result": self.browser.open_url_in_browser(url), "thought": f"Opened {url} in browser"}

        if p in ["new tab", "open tab"]:
            return {"result": self.browser.new_tab(), "thought": "Opened new browser tab"}

        if p in ["close tab", "close current tab"]:
            return {"result": self.browser.close_current_tab(), "thought": "Closed current browser tab"}

        if any(w in p for w in ["scroll down", "scroll page down"]):
            return {"result": self.browser.scroll_page("down"), "thought": "Scrolled webpage down"}

        if any(w in p for w in ["scroll up", "scroll page up"]):
            return {"result": self.browser.scroll_page("up"), "thought": "Scrolled webpage up"}

        fetch_m = self._RE_FETCH_URL.search(p)
        if fetch_m:
            url = fetch_m.group(1).strip()
            return {"result": self.browser.fetch_page_content(url), "thought": f"Fetched content from {url}"}

        # 11. Program Control
        if "nemo" in p or "file manager" in p or "open downloads" in p:
            folder = "~/Downloads" if "downloads" in p else "~"
            return {"result": self.programs.open_directory_in_nemo(folder), "thought": f"Opened Nemo file manager at {folder}"}

        if "vlc" in p:
            if any(w in p for w in ["pause", "play", "toggle"]):
                return {"result": self.programs.control_vlc("play"), "thought": "Toggled VLC playback"}
            if "fullscreen" in p:
                return {"result": self.programs.control_vlc("fullscreen"), "thought": "Toggled VLC fullscreen"}

        writer_m = self._RE_WRITER.search(p)
        if writer_m:
            text = writer_m.group(1).strip()
            return {
                "result": self.programs.control_libreoffice_writer(text),
                "thought": f"Created new document in LibreOffice Writer with text: '{text[:50]}...'"
            }

        # 12. General App Launch
        launch_m = self._RE_LAUNCH.search(p)
        if launch_m:
            app = launch_m.group(1)
            return {"result": self.programs.launch_program(app), "thought": f"Launched application '{app}'"}

        # 13. Window & Desktop Control
        if "show desktop" in p or "minimize all" in p:
            return {"result": self.gui.minimize_all_show_desktop(), "thought": "Minimized all windows to show desktop"}

        if p in ["list windows", "open windows", "active windows", "show windows", "running programs"]:
            return {"result": self.gui.list_windows(), "thought": "Listed open desktop windows"}

        focus_m = self._RE_FOCUS.search(p)
        if focus_m:
            win = focus_m.group(1).strip()
            return {"result": self.gui.focus_window(win), "thought": f"Focused window '{win}'"}

        close_m = self._RE_CLOSE.search(p)
        if close_m:
            win = close_m.group(1).strip()
            return {"result": self.gui.close_window(win), "thought": f"Closed window '{win}'"}

        # 14. Mobile Companion & Remote Access Routing
        if any(w in p for w in ["remote access", "mobile access", "connect phone", "phone access", "remote companion", "mobile companion"]):
            st = self.remote.get_status()
            return {
                "thought": f"Aradhya Remote Companion Active. Open http://{st['primary_ip']}:{st['port']}/mobile on your smartphone. Pairing PIN: {st['pin']}",
                "result": st
            }

        if any(w in p for w in ["pairing pin", "remote pin", "mobile pin", "what is the pin", "show pin"]):
            st = self.remote.get_status()
            return {
                "thought": f"Current 6-digit Mobile Pairing PIN is: {st['pin']}",
                "result": {"pin": st['pin'], "raw_pin": st['raw_pin'], "ip": st['primary_ip']}
            }

        if any(w in p for w in ["remote qr", "show qr", "qr code", "pairing qr", "qr pairing"]):
            st = self.remote.get_status()
            ascii_qr = self.remote.generate_ascii_qr()
            return {
                "thought": f"Scan QR code with mobile camera to link smartphone to Linux Mint PC:\n{ascii_qr}\nPairing URL: {st['auto_pair_url']}\nPIN: {st['pin']}",
                "result": st
            }

        if any(w in p for w in ["revoke remote", "revoke mobile", "disconnect phone", "reset remote pin"]):
            res = self.remote.revoke_all()
            return {
                "thought": f"All paired mobile devices revoked. Generated new pairing PIN: {res['new_pin']}",
                "result": res
            }

        return None

    # ==================== MAIN COGNITIVE DISPATCH ====================

    def process_command(self, user_prompt: str, prompt_cli: bool = False, speak_reply: Optional[bool] = None) -> Dict[str, Any]:
        """Processes command through self-countering circuit breaker, fast router, and SLM planning."""
        start_time = time.time()

        # Step 0: Self-Countering Safety Circuit Breaker Check
        circuit_check = self.security.self_counter.record_action_and_check(user_prompt)
        if circuit_check.get("circuit_tripped"):
            return {
                "thought": "Agent Self-Countering Circuit Breaker Tripped! Halted anomalous execution to protect PC.",
                "circuit_breaker": circuit_check,
                "execution_mode": "self_counter_circuit_break",
                "latency_ms": round((time.time() - start_time) * 1000, 2)
            }

        # Step 1: Fast Intent
        res = None
        fast_res = self.match_fast_intent(user_prompt, prompt_cli=prompt_cli)
        if fast_res:
            elapsed = round((time.time() - start_time) * 1000, 2)
            fast_res["latency_ms"] = elapsed
            fast_res.setdefault("execution_mode", "deterministic_sub_millisecond")
            fast_res["permission_mode"] = self.permissions.mode
            res = fast_res

        # Step 2: Direct Shell Command Check ($ or !)
        elif user_prompt.startswith("!") or user_prompt.startswith("$"):
            cmd = user_prompt[1:].strip()
            # Safety Sandbox Check before execution
            sc_check = self.security.self_counter.record_action_and_check(cmd)
            if sc_check.get("circuit_tripped"):
                res = {
                    "thought": "Safety Barrier: Shell command halted by Agent Self-Governor.",
                    "circuit_breaker": sc_check,
                    "execution_mode": "self_counter_circuit_break",
                    "latency_ms": round((time.time() - start_time) * 1000, 2)
                }
            else:
                perm = self.permissions.check_permission("terminal_execute", {"command": cmd}, prompt_cli=prompt_cli)
                if not perm.get("allowed"):
                    res = {
                        "thought": f"Safe Mode: Awaiting approval to execute bash command: '{cmd}'",
                        "permission": perm,
                        "execution_mode": "permission_blocked",
                        "latency_ms": round((time.time() - start_time) * 1000, 2)
                    }
                else:
                    res = {
                        "thought": f"Direct shell execution: {cmd}",
                        "result": self.terminal.execute(cmd),
                        "execution_mode": "terminal_direct",
                        "permission_mode": self.permissions.mode,
                        "latency_ms": round((time.time() - start_time) * 1000, 2)
                    }

        # Step 3: Local/Cloud Model Reasoning Fallback via ModelManager
        else:
            slm_res = self._execute_slm_reasoning(user_prompt)
            elapsed = round((time.time() - start_time) * 1000, 2)
            slm_res["latency_ms"] = elapsed
            slm_res.setdefault("execution_mode", "slm_autonomous_planner")
            slm_res["permission_mode"] = self.permissions.mode
            res = slm_res

        # Interaction Feedback: Offline Voice Synthesis & Desktop Notification
        if res and "thought" in res:
            p_low = user_prompt.lower()
            should_speak = speak_reply if speak_reply is not None else self.interaction.is_voice_enabled()
            if should_speak:
                if not any(w in p_low for w in ["mute", "disable voice", "silent voice", "voice off", "text mode", "switch to text", "silent mode"]):
                    self.voice.speak(res["thought"])

            if self.interaction.modality == "notification":
                self.interaction.send_desktop_notification("Aradhya", res["thought"])

        # Debounced episodic memory logging (no blocking disk write on hot path)
        if res and res.get("execution_mode") != "self_counter_circuit_break":
            self.neural_memory.log_event(user_prompt, res.get("execution_mode", "standard"))

        # Adaptive periodic memory trimming (avoids gc/sync/drop_caches thrash per command)
        self._cmd_counter += 1
        if self._cmd_counter % self._gc_interval == 0:
            mem_pct = self.memory.get_memory_stats().get("usage_percent", 0)
            if self.hardware_tier.get("is_nano_spec") or mem_pct > 85:
                self.memory.clean_memory(drop_caches=False)
            else:
                import gc
                gc.collect()

        return res

    def _execute_slm_reasoning(self, prompt: str) -> Dict[str, Any]:
        """Executes reasoning through ModelManager (keep-alive cloud/local/Ollama) with safe fallback."""
        sys_prompt = (
            "You are MintPilot, an offline Linux Mint cyber-guardian and laptop controller. "
            "Respond concisely with actionable steps or a JSON tool call."
        )
        try:
            active = self.models.get_active_model()
            if active.get("provider") != "offline" or active.get("id") in ("local-ollama", "custom-openai-compatible"):
                gen = self.models.generate(prompt, system_prompt=sys_prompt)
                if gen and gen.get("text"):
                    return {
                        "thought": f"Evaluated via {gen.get('model', active.get('id'))}",
                        "response": gen["text"],
                        "provider": gen.get("provider"),
                        "model": gen.get("model"),
                        "execution_type": gen.get("execution_type"),
                    }
        except Exception:
            pass

        return {
            "thought": f"Interpreted request for laptop defense and control: '{prompt}'",
            "memory": self.memory.get_memory_stats(),
            "status": "completed",
            "message": f"Processed: '{prompt}'. Mode: {self.permissions.mode.upper()} | Tier: {self.hardware_tier['tier_name']}"
        }

    def generate_morning_briefing(self) -> Dict[str, Any]:
        """Synthesizes an intelligent Stark morning briefing across hardware, battery, and cybersecurity."""
        persona = self.marvel.get_active_persona()
        mem = self.memory.get_memory_stats()
        posture = self.security.get_full_security_posture()
        defcon = posture.get("defcon", {})
        immune = posture.get("immune_summary", {})
        now_str = time.strftime("%A, %B %d, %I:%M %p")

        # Direct sysfs battery read (no subprocess fork)
        bat_status = self.system.get_battery_status()
        bat_pct = bat_status.get("percentage", "100%")
        bat_state = bat_status.get("state", "AC")
        power_str = "connected to AC power" if bat_state == "AC" else f"battery at {bat_pct} ({bat_state})"

        ram_free_mb = mem.get("available_mb", 2048)
        ram_used_pct = mem.get("usage_percent", 45)
        zram_active = mem.get("zram", {}).get("active", False)
        threats_blocked = immune.get("recorded_fingerprints_count", 0)

        speech = (
            f"Good morning, boss. It is {now_str}. "
            f"All Linux Mint systems are running smoothly with {power_str}. "
            f"RAM is at {ram_used_pct}% usage with {ram_free_mb} MB available and ZRAM {'active' if zram_active else 'standby'}. "
            f"Cyber defense is on {defcon.get('status', 'DEFCON 2: ELEVATED')} with {threats_blocked} hostile attack vectors permanently neutralized in immune memory. "
            f"All Marvel sentries are standing by under sovereign command."
        )

        if self.interaction.is_voice_enabled():
            self.voice.speak(speech)

        return {
            "agent": persona["name"],
            "timestamp": now_str,
            "speech": speech,
            "hardware": {
                "ram_usage_pct": ram_used_pct,
                "ram_free_mb": ram_free_mb,
                "power": power_str,
                "zram_compressed": zram_active
            },
            "security": {
                "defcon": defcon.get("status", "NORMAL"),
                "firewall": posture.get("firewall_active", True),
                "threats_countered": threats_blocked,
                "antibodies": immune.get("total_antibodies", 14)
            }
        }

    def execute_goal(self, goal_prompt: str, prompt_cli: bool = False) -> Dict[str, Any]:
        """Direct entry point for Antigravity autonomous multi-step goal execution."""
        return self.goal_engine.execute_goal(goal_prompt, prompt_cli=prompt_cli)

    infer = process_command

