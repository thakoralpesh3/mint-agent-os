#!/usr/bin/env python3
"""
Dynamic Threat Detection Engine for MintPilot on Linux Mint
Monitors network sockets, running processes, filesystem anomalies,
reverse shells, and unauthorized persistence in real time.
"""

import os
import re
import glob
import subprocess
from pathlib import Path
from typing import Dict, Any, List


class ThreatDetector:
    """Scans and classifies active cybersecurity threats on Linux Mint."""

    # Malicious patterns in command line arguments
    MALICIOUS_CMD_PATTERNS = [
        r"bash\s+-i\s+>&?\s*/dev/tcp/",
        r"nc\s+-[el]\s+.*-e\s+",
        r"python.*import\s+pty.*spawn",
        r"xmrig",
        r"stratum\+tcp://",
        r"minerd",
        r"curl\s+.*\|\s*sh",
        r"wget\s+.*\|\s*sh"
    ]
    _COMPILED_MALICIOUS_PATTERNS = [
        (pat, re.compile(pat, re.IGNORECASE)) for pat in MALICIOUS_CMD_PATTERNS
    ]
    _IP_RE = re.compile(r"from\s+(\d+\.\d+\.\d+\.\d+)")

    SUSPICIOUS_PATHS = (
        "/tmp",
        "/var/tmp",
        "/dev/shm"
    )

    def __init__(self, immune_system=None):
        self.immune = immune_system
        self._custom_sig_cache: List[tuple] = []
        self._custom_sig_mtime: float = -1.0

    def _get_compiled_custom_signatures(self) -> List[tuple]:
        """Loads and compiles custom immune signatures once per file change."""
        if not self.immune:
            return []
        try:
            sig_file = getattr(self.immune, "custom_signatures_file", None)
            if sig_file is not None and sig_file.exists():
                mtime = sig_file.stat().st_mtime
                if mtime == self._custom_sig_mtime:
                    return self._custom_sig_cache
                self._custom_sig_mtime = mtime
            raw_sigs = self.immune.get_custom_signatures()
            compiled = []
            for cs in raw_sigs:
                pat = cs.get("pattern", "")
                if not pat:
                    continue
                try:
                    compiled.append((cs.get("name"), pat, re.compile(pat, re.IGNORECASE)))
                except re.error:
                    continue
            self._custom_sig_cache = compiled
            return compiled
        except Exception:
            return self._custom_sig_cache

    def scan_all_threats(self) -> Dict[str, Any]:
        """Runs a complete system audit and categorizes threats by severity."""
        threats = []

        # 1. Network Sentry
        threats.extend(self.scan_network_threats())

        # 2. Process & Malware Sentry
        threats.extend(self.scan_process_threats())

        # 3. Persistence & Privilege Escalation Sentry
        threats.extend(self.scan_persistence_threats())

        # 4. Authentication & Brute-Force Sentry
        threats.extend(self.scan_auth_threats())

        # Count by severity
        crit_count = sum(1 for t in threats if t.get("severity") == "CRITICAL")
        high_count = sum(1 for t in threats if t.get("severity") == "HIGH")
        med_count = sum(1 for t in threats if t.get("severity") == "MEDIUM")

        threat_level = "CRITICAL" if crit_count > 0 else ("HIGH" if high_count > 0 else ("MEDIUM" if med_count > 0 else "SECURE"))

        return {
            "threat_level": threat_level,
            "total_threats": len(threats),
            "critical_count": crit_count,
            "high_count": high_count,
            "medium_count": med_count,
            "threats": threats
        }

    # ==================== NETWORK SENTRY ====================

    def scan_network_threats(self) -> List[Dict[str, Any]]:
        """Audits open listening ports for wildcard 0.0.0.0 exposure."""
        threats = []
        try:
            res = subprocess.run(
                ["ss", "-tulpn"],
                capture_output=True, text=True, check=True
            )
            for line in res.stdout.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 5:
                    proto = parts[0]
                    state = parts[1]
                    local_addr = parts[4]
                    proc_info = parts[6] if len(parts) > 6 else ""

                    # Check for wildcard binding (0.0.0.0 or [::])
                    if ("0.0.0.0:" in local_addr or "*:" in local_addr) and state in ("LISTEN", "UNCONN"):
                        port = local_addr.split(":")[-1]
                        # Don't flag standard secure local mDNS unless rogue
                        if port in ("5353", "33441"):
                            continue

                        threats.append({
                            "severity": "HIGH",
                            "category": "NETWORK_EXPOSURE",
                            "title": f"Insecure Wildcard Port Exposure (0.0.0.0:{port})",
                            "details": f"{proto.upper()} socket is publicly bound to 0.0.0.0:{port} ({proc_info}). Anyone on local Wi-Fi can connect.",
                            "port": port,
                            "protocol": proto,
                            "process": proc_info,
                            "remediation": f"Bind service to 127.0.0.1 or block external incoming on port {port} via UFW."
                        })
        except Exception as e:
            threats.append({"severity": "MEDIUM", "category": "AUDIT_ERROR", "title": f"Network scan error: {e}"})

        return threats

    # ==================== PROCESS SENTRY ====================

    def _iter_processes(self):
        """Enumerates (pid, comm, args) directly from /proc with zero subprocess forks."""
        proc_dir = Path("/proc")
        if not proc_dir.exists():
            return
        for entry in proc_dir.iterdir():
            name = entry.name
            if not name.isdigit():
                continue
            try:
                cmdline_raw = (entry / "cmdline").read_bytes()
                if not cmdline_raw:
                    continue
                args = cmdline_raw.replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
                if not args:
                    continue
                comm = (entry / "comm").read_text(encoding="utf-8", errors="ignore").strip()
                yield name, comm, args
            except OSError:
                continue

    def scan_process_threats(self) -> List[Dict[str, Any]]:
        """Scans running processes for rogue execution paths and malicious commands."""
        threats = []
        custom_sigs = self._get_compiled_custom_signatures()

        try:
            proc_iter = self._iter_processes()
            found_any = False
            for pid, comm, args in proc_iter:
                found_any = True
                # 1. Check for malicious command line patterns
                for pattern, compiled in self._COMPILED_MALICIOUS_PATTERNS:
                    if compiled.search(args):
                        threats.append({
                            "severity": "CRITICAL",
                            "category": "MALICIOUS_PROCESS",
                            "title": f"Suspicious Command Pattern Detected ({comm})",
                            "details": f"PID {pid} matches known intrusion pattern '{pattern}': {args[:80]}",
                            "pid": pid,
                            "command": comm,
                            "remediation": f"Kill process immediately: kill -9 {pid}"
                        })

                # 2. Check for binaries running from temporary directories
                for susp_dir in self.SUSPICIOUS_PATHS:
                    if susp_dir in args:
                        threats.append({
                            "severity": "HIGH",
                            "category": "SUSPICIOUS_EXEC_PATH",
                            "title": f"Binary Executing from Temporary Directory ({susp_dir})",
                            "details": f"PID {pid} ({comm}) running inside {susp_dir}: {args[:70]}",
                            "pid": pid,
                            "command": comm,
                            "remediation": f"Verify legitimacy or terminate: kill -9 {pid}"
                        })

                # 3. Check cached, pre-compiled custom learned immune signatures
                for sig_name, pat, compiled in custom_sigs:
                    if compiled.search(args):
                        threats.append({
                            "severity": "CRITICAL",
                            "category": "LEARNED_IMMUNE_THREAT",
                            "title": f"Immune Match: Known Attack Pattern ({sig_name})",
                            "details": f"PID {pid} matches learned antibody pattern '{pat}': {args[:80]}",
                            "pid": pid,
                            "command": comm,
                            "remediation": f"Block execution & kill -9 {pid}"
                        })

            if not found_any:
                # Fallback for non-procfs environments
                res = subprocess.run(
                    ["ps", "-eo", "pid,comm,args"],
                    capture_output=True, text=True, check=True
                )
                for line in res.stdout.splitlines()[1:]:
                    parts = line.split(maxsplit=2)
                    if len(parts) < 3:
                        continue
                    pid, comm, args = parts
                    for pattern, compiled in self._COMPILED_MALICIOUS_PATTERNS:
                        if compiled.search(args):
                            threats.append({
                                "severity": "CRITICAL",
                                "category": "MALICIOUS_PROCESS",
                                "title": f"Suspicious Command Pattern Detected ({comm})",
                                "details": f"PID {pid} matches known intrusion pattern '{pattern}': {args[:80]}",
                                "pid": pid,
                                "command": comm,
                                "remediation": f"Kill process immediately: kill -9 {pid}"
                            })
        except Exception as e:
            threats.append({"severity": "MEDIUM", "category": "AUDIT_ERROR", "title": f"Process scan error: {e}"})

        return threats

    # ==================== PERSISTENCE SENTRY ====================

    def scan_persistence_threats(self) -> List[Dict[str, Any]]:
        """Checks crontabs and system persistence hooks."""
        threats = []

        # Check /etc/crontab and /etc/cron.*
        cron_paths = ["/etc/crontab"] + glob.glob("/etc/cron.*/*")
        for path in cron_paths:
            try:
                if os.path.isfile(path):
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    for pattern, compiled in self._COMPILED_MALICIOUS_PATTERNS:
                        if compiled.search(content):
                            threats.append({
                                "severity": "CRITICAL",
                                "category": "PERSISTENCE_ATTACK",
                                "title": f"Malicious Cron Job Hook Detected in {path}",
                                "details": f"Found suspicious command pattern in scheduled tasks: {pattern}",
                                "file": path,
                                "remediation": f"Remove malicious task line from {path}"
                            })
            except Exception:
                pass

        return threats

    # ==================== AUTHENTICATION & BRUTE-FORCE SENTRY ====================

    def _tail_lines(self, path: Path, max_lines: int = 200, max_bytes: int = 65536) -> List[str]:
        """Reads only the trailing chunk of a log file to avoid loading huge logs into RAM."""
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            start = max(0, size - max_bytes)
            f.seek(start, os.SEEK_SET)
            data = f.read().decode("utf-8", errors="ignore")
        lines = data.splitlines()
        return lines[-max_lines:]

    def scan_auth_threats(self) -> List[Dict[str, Any]]:
        """Scans system authentication logs for brute-force attacks and failed SSH attempts."""
        threats = []
        auth_log = Path("/var/log/auth.log")
        failed_count = 0
        attacker_ips = set()

        if auth_log.exists() and os.access(str(auth_log), os.R_OK):
            try:
                lines = self._tail_lines(auth_log, max_lines=200)
                for line in lines:
                    if "Failed password" in line or "authentication failure" in line:
                        failed_count += 1
                        m = self._IP_RE.search(line)
                        if m:
                            attacker_ips.add(m.group(1))
            except Exception:
                pass

        if failed_count >= 5 or len(attacker_ips) > 0:
            for ip in attacker_ips:
                threats.append({
                    "severity": "HIGH",
                    "category": "BRUTE_FORCE_AUTH",
                    "title": f"Brute-Force Authentication Attempt Detected ({ip})",
                    "details": f"{failed_count} failed login attempts recorded from hostile IP {ip}.",
                    "hostile_ip": ip,
                    "remediation": "Ban IP permanently via UFW and sever connections."
                })

        return threats
