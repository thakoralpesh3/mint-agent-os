#!/usr/bin/env python3
"""
Persistent Episodic Neural Memory & Teachable Routine Macros for Aradhya Agent OS.
Stores user facts, recent command history, and multi-step voice/text routines
in a lightweight JSON ring-buffer (~/.config/mint-agent/neural_memory.json).
"""

import os
import json
import time
import re
import atexit
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable


DEFAULT_DB_PATH = Path(os.path.expanduser("~/.config/mint-agent/neural_memory.json"))
MAX_FACTS = 200
MAX_EVENTS = 100
FLUSH_DEBOUNCE_SEC = 2.0


class NeuralMemory:
    """Lightweight persistent episodic memory and teachable automation routines."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._dirty = False
        self._flush_timer: Optional[threading.Timer] = None
        self.data = self._load()
        atexit.register(self.flush)

    def _load(self) -> Dict[str, Any]:
        if self.db_path.exists():
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        loaded.setdefault("facts", [])
                        loaded.setdefault("routines", {})
                        loaded.setdefault("events", [])
                        return loaded
            except Exception:
                pass
        return {"facts": [], "routines": {}, "events": []}

    def _save(self) -> None:
        """Atomic compact JSON write (caller holds self._lock)."""
        try:
            tmp_path = self.db_path.with_suffix(".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, separators=(",", ":"))
            tmp_path.replace(self.db_path)
            self._dirty = False
        except Exception:
            pass

    def _schedule_flush(self) -> None:
        """Schedules a debounced async flush so hot-path logging never blocks on disk I/O."""
        self._dirty = True
        if self._flush_timer is not None and self._flush_timer.is_alive():
            return
        timer = threading.Timer(FLUSH_DEBOUNCE_SEC, self.flush)
        timer.daemon = True
        self._flush_timer = timer
        timer.start()

    def flush(self) -> None:
        """Flushes pending dirty state to disk immediately."""
        with self._lock:
            if self._flush_timer is not None:
                self._flush_timer.cancel()
                self._flush_timer = None
            if self._dirty:
                self._save()

    def remember(self, fact: str, tag: str = "general") -> Dict[str, Any]:
        """Stores a user fact or preference in persistent episodic memory."""
        fact_clean = fact.strip()
        if not fact_clean:
            return {"status": "failed", "error": "Empty memory fact."}

        entry = {
            "id": int(time.time() * 1000),
            "fact": fact_clean,
            "tag": tag,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        with self._lock:
            self.data["facts"].append(entry)
            if len(self.data["facts"]) > MAX_FACTS:
                self.data["facts"] = self.data["facts"][-MAX_FACTS:]
            self._save()
            total = len(self.data["facts"])
        return {"status": "saved", "entry": entry, "total_facts": total}

    def recall(self, query: str = "", limit: int = 5) -> Dict[str, Any]:
        """Retrieves matching facts and recent events using token overlap scoring."""
        q_tokens = set(re.findall(r"\w+", query.lower()))
        with self._lock:
            facts = list(self.data.get("facts", []))
            recent_events = list(self.data.get("events", [])[-5:])

        if not q_tokens:
            matches = list(reversed(facts[-limit:]))
        else:
            scored = []
            for item in facts:
                f_tokens = set(re.findall(r"\w+", item["fact"].lower()))
                overlap = len(q_tokens & f_tokens)
                if overlap > 0:
                    scored.append((overlap, item))
            scored.sort(key=lambda x: (x[0], x[1]["id"]), reverse=True)
            matches = [x[1] for x in scored[:limit]]

        return {
            "query": query,
            "matches": matches,
            "match_count": len(matches),
            "recent_events": recent_events
        }

    def forget(self, query: str) -> Dict[str, Any]:
        """Removes facts matching the query."""
        q_low = query.strip().lower()
        if not q_low:
            return {"status": "failed", "error": "Specify what to forget."}
        with self._lock:
            before = len(self.data["facts"])
            self.data["facts"] = [f for f in self.data["facts"] if q_low not in f["fact"].lower()]
            removed = before - len(self.data["facts"])
            if removed:
                self._save()
            remaining = len(self.data["facts"])
        return {"status": "success", "removed": removed, "remaining": remaining}

    def log_event(self, prompt: str, mode: str) -> None:
        """Records a non-trivial command event in the rolling ring buffer (debounced write)."""
        p_clean = prompt.strip()
        if not p_clean or p_clean.lower() in {"status", "help", "exit"}:
            return
        with self._lock:
            self.data["events"].append({
                "prompt": p_clean[:120],
                "mode": mode,
                "ts": time.strftime("%H:%M:%S")
            })
            if len(self.data["events"]) > MAX_EVENTS:
                self.data["events"] = self.data["events"][-MAX_EVENTS:]
            self._schedule_flush()

    def save_routine(self, name: str, steps_text: str) -> Dict[str, Any]:
        """Teaches Aradhya a named multi-step routine (steps split by 'then' or ';')."""
        key = name.strip().lower()
        steps = [s.strip() for s in re.split(r"\s+then\s+|;", steps_text, flags=re.IGNORECASE) if s.strip()]
        if not key or not steps:
            return {"status": "failed", "error": "Provide a routine name and at least one step."}
        self.data["routines"][key] = {
            "name": name.strip(),
            "steps": steps,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        self._save()
        return {"status": "saved", "routine": key, "steps": steps}

    def list_routines(self) -> Dict[str, Any]:
        return {"routines": self.data.get("routines", {}), "count": len(self.data.get("routines", {}))}

    def run_routine(self, name: str, executor: Callable[[str], Dict[str, Any]]) -> Dict[str, Any]:
        """Executes a stored routine step-by-step, halting if a safety barrier trips."""
        key = name.strip().lower()
        routine = self.data.get("routines", {}).get(key)
        if not routine:
            return {"status": "not_found", "error": f"Routine '{name}' not found."}

        results = []
        for idx, step in enumerate(routine["steps"], start=1):
            step_res = executor(step)
            results.append({"step": idx, "command": step, "thought": step_res.get("thought", "Executed")})
            if step_res.get("execution_mode") == "self_counter_circuit_break":
                return {
                    "status": "halted_by_safety",
                    "routine": key,
                    "completed_steps": results
                }

        return {
            "status": "completed",
            "routine": key,
            "steps_executed": len(results),
            "results": results
        }

    def get_summary(self) -> Dict[str, Any]:
        return {
            "facts_count": len(self.data.get("facts", [])),
            "routines_count": len(self.data.get("routines", {})),
            "events_count": len(self.data.get("events", [])),
            "recent_facts": self.data.get("facts", [])[-5:],
            "routines": list(self.data.get("routines", {}).keys())
        }
