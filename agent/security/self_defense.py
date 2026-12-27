#!/usr/bin/env python3
"""
PC Self-Defense & Anti-Tamper Guardian for MintPilot
Protects the agent's core processes, configuration files, systemd services,
SSH keys, and root privileges against tampering, deletion, or hijacking.
"""

import os
import time
import hashlib
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
AGENT_DIR = ROOT_DIR / "agent"
TRIPWIRE_DB = AGENT_DIR / "config" / "integrity_hashes.json"
FULL_REHASH_INTERVAL_SEC = 300.0


class SelfDefenseGuardian:
    """Guards the agent and critical system files against tampering."""

    CRITICAL_FILES = [
        AGENT_DIR / "main.py",
        AGENT_DIR / "cli.py",
        AGENT_DIR / "brain" / "inference.py",
        AGENT_DIR / "core" / "permission_manager.py",
        AGENT_DIR / "config" / "settings.json",
        ROOT_DIR / "iso_builder" / "configs" / "mint-agent.service"
    ]

    def __init__(self):
        self.tripwire_db = TRIPWIRE_DB
        self._hash_cache: Dict[str, Tuple[int, int, str]] = {}
        self._last_full_rehash: float = 0.0
        self._baseline_cache: Dict[str, str] = {}
        self._baseline_mtime: float = -1.0
        self._ensure_integrity_baseline()

    def _hash_file(self, filepath: Path, use_cache: bool = True) -> str:
        """Computes SHA-256 hash of a file, reusing cache when (mtime_ns, size) match."""
        if not filepath.exists():
            return "FILE_MISSING"
        key = str(filepath)
        try:
            st = filepath.stat()
            if use_cache and (time.monotonic() - self._last_full_rehash) < FULL_REHASH_INTERVAL_SEC:
                cached = self._hash_cache.get(key)
                if cached and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
                    return cached[2]
        except OSError:
            return "FILE_MISSING"

        h = hashlib.sha256()
        with open(filepath, "rb") as f:
            while chunk := f.read(8192):
                h.update(chunk)
        digest = h.hexdigest()
        self._hash_cache[key] = (st.st_mtime_ns, st.st_size, digest)
        return digest

    def _baseline_key(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
        except ValueError:
            return str(path)

    def _resolve_baseline_path(self, key: str) -> Path:
        p = Path(key)
        return p if p.is_absolute() else (ROOT_DIR / p)

    def _ensure_integrity_baseline(self):
        """Creates an initial cryptographic tripwire baseline if not present."""
        if not self.tripwire_db.exists():
            baseline = {}
            for path in self.CRITICAL_FILES:
                if path.exists():
                    baseline[self._baseline_key(path)] = self._hash_file(path, use_cache=False)
            self.tripwire_db.parent.mkdir(parents=True, exist_ok=True)
            with open(self.tripwire_db, "w", encoding="utf-8") as f:
                json.dump(baseline, f, indent=2)
            self._baseline_cache = baseline
            self._baseline_mtime = self.tripwire_db.stat().st_mtime

    def _load_baseline(self) -> Dict[str, str]:
        mtime = self.tripwire_db.stat().st_mtime
        if mtime != self._baseline_mtime or not self._baseline_cache:
            with open(self.tripwire_db, "r", encoding="utf-8") as f:
                self._baseline_cache = json.load(f)
            self._baseline_mtime = mtime
        return self._baseline_cache

    def verify_integrity(self, force_rehash: bool = False) -> Dict[str, Any]:
        """Verifies cryptographic hashes against the verified baseline."""
        if not self.tripwire_db.exists():
            self._ensure_integrity_baseline()

        if force_rehash or (time.monotonic() - self._last_full_rehash) >= FULL_REHASH_INTERVAL_SEC:
            use_cache = False
            self._last_full_rehash = time.monotonic()
        else:
            use_cache = True

        baseline = self._load_baseline()
        tampered_files = []
        verified_count = 0

        for path_str, expected_hash in baseline.items():
            path = self._resolve_baseline_path(path_str)
            if not path.exists():
                tampered_files.append({"file": path_str, "status": "deleted_or_missing"})
                continue
            current_hash = self._hash_file(path, use_cache=use_cache)
            if current_hash != expected_hash:
                tampered_files.append({
                    "file": path_str,
                    "status": "hash_mismatch_modified",
                    "expected": expected_hash[:12] + "...",
                    "current": current_hash[:12] + "..."
                })
            else:
                verified_count += 1

        is_intact = len(tampered_files) == 0
        return {
            "status": "secure" if is_intact else "tampering_detected",
            "is_intact": is_intact,
            "verified_files": verified_count,
            "tampered_files": tampered_files
        }

    def update_integrity_baseline(self) -> Dict[str, Any]:
        """Updates baseline hashes after an intentional authorized code upgrade."""
        baseline = {}
        for path in self.CRITICAL_FILES:
            if path.exists():
                baseline[self._baseline_key(path)] = self._hash_file(path, use_cache=False)
        with open(self.tripwire_db, "w", encoding="utf-8") as f:
            json.dump(baseline, f, indent=2)
        self._baseline_cache = baseline
        self._baseline_mtime = self.tripwire_db.stat().st_mtime
        self._last_full_rehash = time.monotonic()
        return {"status": "baseline_updated", "count": len(baseline)}

    def audit_credentials_and_privileges(self) -> Dict[str, Any]:
        """Audits SSH keys, sudoers, and root permissions for privilege escalation."""
        findings = []

        # 1. SSH directory permissions
        ssh_dir = Path(os.path.expanduser("~/.ssh"))
        if ssh_dir.exists():
            stat_info = os.stat(ssh_dir)
            mode = oct(stat_info.st_mode)[-3:]
            if mode not in ["700", "750"]:
                findings.append({
                    "severity": "HIGH",
                    "issue": f"Insecure ~/.ssh directory permissions ({mode}). Should be 700.",
                    "fix": "chmod 700 ~/.ssh"
                })

            for key in ssh_dir.glob("id_*"):
                if not key.name.endswith(".pub"):
                    key_mode = oct(os.stat(key).st_mode)[-3:]
                    if key_mode not in ["600", "400"]:
                        findings.append({
                            "severity": "HIGH",
                            "issue": f"Insecure private key permissions for {key.name} ({key_mode}).",
                            "fix": f"chmod 600 {key}"
                        })

        # 2. Check /etc/sudoers.d/ for loose files
        sudoers_d = Path("/etc/sudoers.d")
        if sudoers_d.exists():
            for f in sudoers_d.iterdir():
                if f.is_file():
                    mode = oct(os.stat(f).st_mode)[-3:]
                    if mode != "440":
                        findings.append({
                            "severity": "CRITICAL",
                            "issue": f"Loose sudoers configuration file: {f.name} ({mode}). Must be 0440.",
                            "fix": f"sudo chmod 0440 {f}"
                        })

        return {
            "status": "secure" if not findings else "vulnerabilities_found",
            "findings_count": len(findings),
            "findings": findings
        }
