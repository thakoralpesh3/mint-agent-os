# 🍃 Linux Mint AI Agent Edition (MintPilot OS)

[![GitHub](https://img.shields.io/badge/GitHub-thakoralpesh3%2Fmint--agent--os-181717?logo=github)](https://github.com/thakoralpesh3/mint-agent-os)
[![24/7 Online OS Simulator](https://img.shields.io/badge/24%2F7_Online_Simulator-Live_Demo-87cf3e?logo=linuxmint)](https://thakoralpesh3.github.io/mint-agent-os/)
[![Cyber Defense](https://img.shields.io/badge/Security-Autonomous_PC_Defense-2ecc71?logo=shield)](https://github.com/thakoralpesh3/mint-agent-os)
[![Base OS](https://img.shields.io/badge/Base_OS-Linux_Mint_22.3-87cf3e?logo=linuxmint)](https://linuxmint.com/)
[![WebUI](https://img.shields.io/badge/WebUI-Open_WebUI_Offline-2ecc71)](http://localhost:8888)
[![Turbo Mode](https://img.shields.io/badge/Execution-Turbo_Autonomous-ff4757)](https://github.com/thakoralpesh3/mint-agent-os)
[![RAM Target](https://img.shields.io/badge/RAM_Target-2GB--4GB_Compatible-blue)](https://linuxmint.com/)

An autonomous, customized **Linux Mint Operating System** equipped with **MintPilot** — an inbuilt offline AI agent acting as both a **total laptop controller** and an autonomous **Cybersecurity Guardian & PC Defense System**, paired with an embedded **Open WebUI** and a **24/7 online interactive desktop simulator** hosted live on GitHub!

---

## 💾 1. Download MintPilot Agent OS & Make Bootable USB

Get the full operating system ISO image or flash it directly to a USB drive to boot on any physical laptop or PC.

[![Download ISO](https://img.shields.io/badge/📥_Download-MintPilot_Agent_OS_ISO_(v1.0.0)-87cf3e?style=for-the-badge&logo=linuxmint)](https://github.com/thakoralpesh3/mint-agent-os/releases/latest)
[![Create Bootable USB](https://img.shields.io/badge/⚡_Tool-Automated_Bootable_USB_Flasher-blue?style=for-the-badge&logo=gnubash)](https://github.com/thakoralpesh3/mint-agent-os#option-a-automated-linux-terminal-flasher-safest--easiest)
[![Ventoy Drag-and-Drop](https://img.shields.io/badge/📁_Ventoy-Drag_&_Drop_ISO-purple?style=for-the-badge)](https://github.com/thakoralpesh3/mint-agent-os#option-b-ventoy-drag--drop-iso-recommended-for-all-users)

### 📥 Download Options:
1. **Direct Live Bootable ISO Image**:
   - **[Download LinuxMint-AI-Agent-Edition.iso (GitHub Releases)](https://github.com/thakoralpesh3/mint-agent-os/releases/latest)**
   - Base: **Linux Mint 22.3 (Zena) 64-bit Cinnamon**
   - Architecture: **x86_64** (UEFI & Legacy BIOS bootable)
   - Builds from current source include MintPilot Daemon, Open WebUI, Offline Qwen SLM, Cyber Guardian, DEFCON Matrix, and Google Antigravity IDE. Published ISOs need to be rebuilt from this source to include Antigravity.
2. **In-Place Upgrade (Convert existing Linux Mint without USB or reformatting)**:
   ```bash
   curl -sSL https://raw.githubusercontent.com/thakoralpesh3/mint-agent-os/main/upgrade_mint_to_agent_os.sh | sudo bash
   ```
   The upgrade installs Antigravity from Google's signed apt repository. An internet connection and an `amd64` system are required.

---

### ⚡ 4 Ways to Make a Bootable USB Drive:

#### Option A: Automated Linux Terminal Flasher (Safest & Easiest)
We provide an interactive script in the repository that automatically detects your USB drive, protects your internal system disk from accidental erasure, and writes the bootable ISO:

```bash
# Clone repository or navigate to directory:
git clone https://github.com/thakoralpesh3/mint-agent-os.git
cd mint-agent-os

# Run the automated bootable USB creator:
sudo ./make_bootable_usb.sh
```

#### Option B: Ventoy (Drag & Drop ISO — Recommended for All Users)
Ventoy is the easiest way to make a multi-boot USB on Windows, macOS, or Linux without wiping your drive every time:
1. Download and install **[Ventoy](https://www.ventoy.net/en/download.html)** onto your USB flash drive (8GB+ recommended).
2. Download `LinuxMint-AI-Agent-Edition.iso` from [GitHub Releases](https://github.com/thakoralpesh3/mint-agent-os/releases/latest).
3. Simply **copy and paste the `.iso` file directly into your USB drive folder** in File Explorer / Nemo / Finder.
4. Plug the USB into any laptop and power on. Ventoy will boot and display MintPilot Agent OS in the boot menu!

#### Option C: Graphical Flashers (BalenaEtcher / Rufus / Raspberry Pi Imager)
Works on Windows, Mac, and Linux:
1. Download **[BalenaEtcher](https://etcher.balena.io/)** or **[Rufus](https://rufus.ie/)** (for Windows).
2. Select the downloaded `LinuxMint-AI-Agent-Edition.iso`.
3. Select your USB drive as the target.
4. Click **Flash / Start** and wait for completion.

#### Option D: Native Linux Command Line (`dd`)
```bash
# 1. Identify your USB drive (e.g., sdb, sdc - DO NOT use your OS drive!):
lsblk

# 2. Unmount any active partitions on the USB:
sudo umount /dev/sdX*

# 3. Flash the ISO (replace /dev/sdX with your USB drive):
sudo dd if=LinuxMint-AI-Agent-Edition.iso of=/dev/sdX bs=4M status=progress conv=fdatasync
```

---

### 💻 How to Boot from USB on Any PC / Laptop:
1. Plug the USB into a USB 3.0 / USB-C port while the PC is turned off.
2. Power on the PC and immediately press the **Boot Menu Key** repeatedly:
   - **Lenovo / ThinkPad:** `F12` (or `Fn + F12`)
   - **Dell / Alienware:** `F12`
   - **HP / Pavilion / Omen:** `F9` or `Esc`
   - **Asus / ROG:** `F8`, `Del`, or `Esc`
   - **Acer / Predator:** `F12`
   - **MSI:** `F11`
   - **Apple Mac (Intel):** Hold `Option / Alt` at startup
3. Select your USB drive from the menu and press `Enter`.
4. The system will boot into the **MintPilot Agent OS Live Environment** with full offline AI laptop control and cyber defense ready!

---

## 🌐 2. Try the 24/7 Online OS Simulator Now!

Experience the Linux Mint AI Agent OS & Cyber Defense Guardian directly in your browser:

👉 **[Launch Online 24/7 Linux Mint OS Simulator](https://thakoralpesh3.github.io/mint-agent-os/)**

### Interactive Features Online:
- **Cinnamon 22.3 Desktop**: Drag, resize, maximize, and stack windows.
- **🛡️ Cyber Defense Guardian Window**: View live Cybersecurity Hardening Score (92/100), active UFW firewall shield, anti-tamper tripwire, and 1-click threat scan.
- **🍃 MintPilot Open WebUI Window**: Chat with the agent, toggle **⚡ Turbo vs 🛡️ Safe Mode**, and monitor live RAM/CPU gauges.
- **💻 Functional Bash Terminal**: Test commands (`mint-agent --security`, `mint-agent --scan-threats`, `mint-agent --lockdown`, `neofetch`, `free -h`).
- **🦊 Firefox & 📁 Nemo Files**: Simulated web browsing and directory exploration.
- **Floating HUD Overlay**: Press **`Super + Space`** to trigger the command bar.

---

## 🛡️ 2. PC Self-Defense & Autonomous Threat Protection

MintPilot protects the computer against malware, unauthorized intrusions, network exposures, and process hijacking:

```mermaid
graph TD
    subgraph PC Self-Defense
        Tripwire["SHA-256 Anti-Tamper Tripwire (/opt/mint-agent, configs)"] --> Sentry["Watchdog & Process Respawn"]
        CredShield["Credential & SSH Shield (~/.ssh: 0700, sudoers: 0440)"] --> Sentry
    end

    subgraph Dynamic Threat Detection
        NetAudit["Network Sentry: ss -tulpn wildcard 0.0.0.0 exposures"]
        ProcAudit["Process Sentry: /tmp execution, reverse shells, crypto-miners"]
        PersistAudit["Persistence Sentry: /etc/cron.*, rogue systemd services"]
        
        NetAudit --> ThreatClassifier{"Threat Severity Engine (CRITICAL / HIGH / MEDIUM)"}
        ProcAudit --> ThreatClassifier
        PersistAudit --> ThreatClassifier
    end

    subgraph Autonomous Remediation
        ThreatClassifier --> ModeCheck{"Mode Check"}
        ModeCheck -->|⚡ Turbo Mode| AutoNeutralize["Autonomous Remediation: Kill PID, UFW Deny IP, Close Port"]
        ModeCheck -->|🛡️ Safe Mode| UserAlert["Interactive Alert Modal: User Approves Action"]
        
        LockdownMode["Emergency Lockdown Mode: Strict Inbound Drop, Ports Secured"]
    end
```

### Key Defensive Capabilities:
1. **Cryptographic Anti-Tamper Tripwire ([`self_defense.py`](file:///home/alpesh/mint-agent-os/agent/security/self_defense.py))**:
   - Computes SHA-256 checksums of core binaries, config files, and systemd services.
   - Detects if an unauthorized user or malware modifies agent files or root configurations.
   - Enforces strict permissions on `~/.ssh/` (0700/0600) and `/etc/sudoers.d/` (0440).
2. **Dynamic Threat Detection ([`threat_detector.py`](file:///home/alpesh/mint-agent-os/agent/security/threat_detector.py))**:
   - **Network Sentry**: Scans all active listening sockets; flags insecure wildcard `0.0.0.0` bindings.
   - **Process & Anomaly Sentry**: Identifies binaries executing from `/tmp` or `/dev/shm`, crypto-miners, and hidden reverse shells (`bash -i >& /dev/tcp/`).
   - **Persistence Sentry**: Monitors `/etc/cron.*`, crontabs, and new systemd units.
3. **Automated Defensive Remediation ([`remediation.py`](file:///home/alpesh/mint-agent-os/agent/security/remediation.py))**:
   - **In Turbo Mode**: Neutralizes threats autonomously (force-kills malicious processes, blocks hostile IPs via UFW firewall).
   - **In Safe Mode**: Alerts the user with threat severity and a 1-click "Approve Neutralization" button.
   - **Emergency Lockdown Mode**: Enforces strict default-deny incoming firewall policy and isolates external ports.
   - **Security Score (0–100)**: Evaluates hardening based on CIS Linux & SAIF benchmarks.

---

## ⚡ 3. Turbo Mode vs Safe Mode (Antigravity-Style)

| Feature | ⚡ Turbo Mode (Autonomous) | 🛡️ Safe Mode (Guarded) |
| :--- | :--- | :--- |
| **Philosophy** | Antigravity-style autonomous multi-step execution | Guarded execution with human-in-the-loop oversight |
| **Threat Remediation** | **Autonomous**. Immediately terminates threats & blocks IPs | Prompts user before modifying firewall or killing processes |
| **Sensitive Actions** | Auto-approved (bash scripts, browser clicks, file writes) | Triggers WebUI approval modal or CLI `[y/N]` prompt |
| **Self-Healing** | Automatically retries alternative paths on error | Notifies user and requests guidance on error |
| **How to Toggle** | Click toggle switch in WebUI or run `mint-agent --turbo` | Click toggle switch in WebUI or run `mint-agent --safe` |
---

## 🗣️ 4. User Interaction Options & Modalities

MintPilot provides extensive, customizable options for **how the agent communicates, listens, and interacts** with the user across 4 comprehensive pillars:

```mermaid
graph TD
    User([User]) <--> InteractionHub[Interaction Governance Hub]

    subgraph "1. Modality Channels"
        InteractionHub <--> WebUI[Visual WebUI & Chat]
        InteractionHub <--> Voice[Offline Speech TTS/STT Piper / spd-say]
        InteractionHub <--> HUD[Spotlight Floating HUD Super+Space]
        InteractionHub <--> Toast[Desktop Notifications libnotify]
        InteractionHub <--> CLI[Terminal Interactive REPL]
    end

    subgraph "2. Communication Personas & Depth"
        InteractionHub --> Concise[⚡ Concise: Terse 1-Liner Action Confirmations]
        InteractionHub --> Normal[🍃 Normal: Balanced Conversational Explanations]
        InteractionHub --> Detailed[📖 Detailed: Mentor Breakdown & Underlying CLI Commands]
        InteractionHub --> Security[🛡️ Security Auditor: DEFCON & Risk Telemetry]
    end

    subgraph "3. Ambient Proactivity"
        InteractionHub --> Reactive[🤫 Reactive: Speaks/Acts ONLY when Commanded]
        InteractionHub --> Balanced[⚖️ Balanced: Quiet, Alerts on Threats/Low Battery]
        InteractionHub --> Proactive[🚀 Proactive: Ambient Copilot & Optimization Suggestions]
    end

    subgraph "4. Autonomy & Safeguards"
        InteractionHub --> Turbo[⚡ Turbo Mode: Autonomous Multi-Step Execution]
        InteractionHub --> Safe[🛡️ Safe Mode: Confirms Sensitive/Destructive Actions]
    end
```

### 🎛️ Interaction Configuration Options:

| Setting Category | Options Available | Description & Purpose |
|---|---|---|
| **Modality Channel** | `text`, `voice`, `hybrid`, `hud`, `notification`, `cli` | Controls where and how messages are delivered. `voice` provides 100% offline spoken replies via Piper/spd-say; `hud` provides instant `Super+Space` overlay. |
| **Communication Style** | `concise`, `normal`, `detailed`, `security_auditor` | Controls explanation depth. `concise` outputs 1-liners; `detailed` explains thought process and underlying system commands; `security_auditor` outputs DEFCON telemetry. |
| **Ambient Proactivity** | `reactive`, `balanced`, `proactive` | `reactive` stays silent until spoken to; `balanced` alerts on low battery/threats; `proactive` acts as an ambient copilot suggesting system tune-ups. |
| **Voice Synthesizer** | `piper` (Neural ONNX), `spd-say` (Mint default), `espeak-ng` | Configures speech engine, playback speed (100–300 wpm), and audio output. |
| **Permission Guard** | `turbo`, `safe` | Controls whether sensitive actions execute autonomously or require user confirmation. |

### 💻 Instant CLI Configuration Commands:
```bash
# View active interaction status and preferences:
mint-agent --interaction

# Change communication style on-the-fly:
mint-agent --verbosity concise          # Terse 1-liners
mint-agent --verbosity detailed         # Deep mentor explanations
mint-agent --verbosity security_auditor # DEFCON & threat telemetry

# Configure interaction modality & spoken voice:
mint-agent --modality hybrid            # Both visual UI and spoken replies
mint-agent --voice-reply on             # Enable offline spoken replies
mint-agent --voice-reply off            # Silent visual mode

# Adjust background proactivity:
mint-agent --proactivity proactive      # Ambient copilot suggestions
mint-agent --proactivity reactive       # Speak only when asked
```

### 🗣️ Natural Language Voice & Interaction Prompts:
You can also reconfigure the agent on-the-fly simply by talking to it in WebUI or Terminal:
- *"enable voice"* or *"talk to me"* $\rightarrow$ Enables offline spoken voice replies.
- *"be concise"* or *"concise mode"* $\rightarrow$ Switches to brief, minimalist one-liner responses.
- *"explain everything"* or *"detailed mode"* $\rightarrow$ Shows step-by-step reasoning and CLI commands.
- *"be proactive"* $\rightarrow$ Arms ambient copilot system suggestions.
- *"interaction options"* $\rightarrow$ Opens the User Interaction Control Center.

---

## 🌐 4. Inbuilt Offline Open WebUI Dashboard

The embedded WebUI runs locally on **`http://127.0.0.1:8888`** and consumes less than **25MB RAM**:

- **🛡️ Cyber Defense Tab:** Live Security Health Score widget (0-100), active firewall status, network exposure inspector, and live threat feed with 1-click remediation.
- **💬 Chat & Agent Telemetry:** Conversational chat interface with streaming thoughts, latency metrics, and quick action chips.
- **🌐 Browser Controller:** Visual URL navigation bar, tab management, and memory-efficient page content extractor.
- **🖥️ Desktop Programs & PC:** One-click launcher grid for LibreOffice, VLC, Nemo, Terminal, and active desktop windows manager.
- **OpenAI-Compatible API:** `/v1/models` and `/v1/chat/completions`.

---

## 💻 5. Laptop, Program & Browser Capabilities

| Subsystem | Capabilities | Underlying Tooling |
| :--- | :--- | :--- |
| **🛡️ Cyber Defense** | Real-time threat detection, anti-tamper tripwire, UFW firewall, emergency lockdown | `SecurityGuardian`, `ufw` |
| **🌐 Web Browsers** | Open URLs, new/close tabs, switch tabs, scroll, search Google, extract page text/links | Firefox, Chrome, `BrowserController` |
| **📝 Office Software** | Create documents in LibreOffice Writer, type text, save to disk, open spreadsheets in Calc | `libreoffice`, `ProgramController` |
| **🎬 Media Players** | Play, pause, toggle fullscreen, seek, and control VLC | `vlc`, `ProgramController` |
| **📁 File Management** | Open folders, browse files in Nemo file manager | `nemo`, `gio` |
| **🔊 Sound & Audio** | Set volume (0-150%), toggle mute/unmute, query volume | `pactl` / `amixer` |
| **💡 Display** | Set brightness (1-100%), query brightness | `brightnessctl` |
| **⚡ Power & Battery** | Battery telemetry, lock workstation, sleep, reboot, shutdown | `upower`, `systemctl`, `cinnamon-screensaver-command` |
| **📶 Wi-Fi & Network** | Scan nearby Wi-Fi, connect to SSID, airplane mode | `nmcli` |
| **🪟 GUI Windows** | List open windows, focus/switch window, close window, show desktop | `wmctrl`, `xdotool` |
| **🖱️ Mouse & Keyboard** | Move cursor, click, drag, type keystrokes, shortcuts (`Ctrl+C`, `Alt+Tab`) | `xdotool`, `pyautogui` |

---

## 🧠 6. Strict Linux Mint PC Compatibility (2GB-4GB RAM)

- **Ultra-Lean Runtime:** WebUI, Agent daemon, and Security Guardian consume **<35MB RAM** combined.
- **Hardware-Adaptive SLM Tiering:**
  - **Tier 1 (2GB - 4GB RAM):** `Qwen2.5-0.5B-Instruct` (~400MB RAM) or `Qwen2.5-Coder-1.5B-Q4_K_M` (~1.1GB RAM) via CPU-optimized GGUF.
  - **Tier 2 (8GB - 12GB RAM):** `Qwen2.5-3B-Instruct` or `Llama-3.2-3B`.
  - **Tier 3 (16GB+ RAM / GPU):** `Qwen2.5-7B-Instruct` or `Mistral-Nemo-12B`.
- **Memory Guard:** Monitored via `/proc/meminfo`. If available RAM drops below threshold, automatically triggers garbage collection and filesystem sync.

---

## 🚀 7. Quick Start: Testing Locally

```bash
# 1. Check Full Cybersecurity Posture Score:
python3 /home/alpesh/mint-agent-os/agent/cli.py --security

# 2. Run Deep Threat Scan:
python3 /home/alpesh/mint-agent-os/agent/cli.py --scan-threats

# 3. Emergency PC Lockdown:
python3 /home/alpesh/mint-agent-os/agent/cli.py --lockdown

# 4. Launch Inbuilt Open WebUI Dashboard:
python3 /home/alpesh/mint-agent-os/agent/webui/server.py 8888
# Open http://localhost:8888 in your browser!

# 5. Natural Language Commands:
python3 /home/alpesh/mint-agent-os/agent/cli.py --turbo "security status"
python3 /home/alpesh/mint-agent-os/agent/cli.py --turbo "scan for threats"
python3 /home/alpesh/mint-agent-os/agent/cli.py --turbo "harden firewall"
```

---

## 🔄 8. Option: Upgrade an Existing Linux Mint OS to MintPilot Agent OS

If you already have a PC or laptop running **Linux Mint (21.x or 22.x Cinnamon / MATE / XFCE)**, you do not need to format your disk or reinstall from scratch. You can transform your existing system into **MintPilot Agent OS** with a single command:

### 1-Line Universal Upgrade:
```bash
curl -sSL https://raw.githubusercontent.com/thakoralpesh3/mint-agent-os/main/upgrade_mint_to_agent_os.sh | sudo bash
```

### What the Upgrade Automates:
1. **Dependency Installation:** Automatically installs `brightnessctl`, `pulseaudio-utils`, `xdotool`, `wmctrl`, `maim`, `tesseract-ocr`, `speech-dispatcher`, `ufw`, and `git`.
2. **Polkit Passwordless Control:** Installs `/etc/polkit-1/rules.d/99-mint-agent-permissions.rules` so the agent can adjust brightness, audio, battery, power, and Wi-Fi without nagging password dialogs.
3. **Background Daemon:** Deploys and enables `mint-agent.service` systemd unit under your desktop user.
4. **Desktop Integration:** Installs application shortcuts in the Cinnamon Start Menu (`mint-agent-webui.desktop`) and places a launcher icon on your desktop.
5. **Global CLI Command:** Registers `/usr/local/bin/mint-agent` accessible from any terminal.
6. **Cyber Defense Hardening:** Generates initial SHA-256 cryptographic tripwires, configures UFW firewall, and deploys canary honeypots.

### Checking for In-Place Updates:
```bash
# Check if a new version is available upstream:
mint-agent --check-update

# Perform in-place upgrade from GitHub:
mint-agent --update-os
```

---

## 🧠 9. Customizing & Switching AI Models (Offline & Online)

Users have complete freedom to choose and change the underlying AI model powering the agent, supporting both **100% offline local SLMs** and **online frontier cloud models**:

### Available AI Model Ecosystem:

| Provider | Model Identifier | Type | RAM / Speed | Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **Offline SLM** | `qwen2.5-0.5b-instruct` | Local GGUF | **400MB RAM** | Default Tier 1 for low-spec (2GB-4GB) laptops |
| **Offline SLM** | `qwen2.5-coder-1.5b` | Local GGUF | **1.1GB RAM** | High-precision coding and OS automation |
| **Offline SLM** | `deepseek-r1-distill-1.5b` | Local GGUF | **1.2GB RAM** | Offline extended reasoning & verification |
| **Offline SLM** | `qwen2.5-3b-instruct` | Local GGUF | **2.2GB RAM** | Tier 2 balanced multi-tasking |
| **Offline SLM** | `qwen2.5-7b-instruct` | Local GGUF | **5.0GB RAM** | Tier 3 high-performance local AI |
| **Offline SLM** | `local-ollama` | Local daemon | Configurable | Connects to `http://localhost:11434` |
| **Online Cloud** | `gemini-2.5-flash` | Google Cloud | Ultra-Fast (<300ms) | Multimodal, web-aware, generous free tier |
| **Online Cloud** | `gemini-2.5-pro` | Google Cloud | Deep Reasoning | Complex multi-turn autonomous problem solving |
| **Online Cloud** | `gpt-4o-mini` | OpenAI Cloud | Fast | Cost-effective cloud model |
| **Online Cloud** | `gpt-4o` | OpenAI Cloud | Standard | Flagship omni-model |
| **Online Cloud** | `claude-3-5-haiku` | Anthropic Cloud | Very Fast | Fast tool-use precision |
| **Online Cloud** | `claude-3-5-sonnet` | Anthropic Cloud | Deep Thinking | Industry-leading computer-use agent |
| **Custom API** | `custom-openai-compatible` | Custom URL | Configurable | Connect to Groq, OpenRouter, LocalAI, vLLM |

### How Users Can Switch AI Models:

#### Method A: Via Command Line (CLI)
```bash
# 1. View all offline and online models:
mint-agent --list-models

# 2. Switch to an offline model:
mint-agent --set-model qwen2.5-1.5b

# 3. Configure API key and switch to Google Gemini:
mint-agent --set-key gemini YOUR_GEMINI_API_KEY
mint-agent --set-model gemini-2.5-flash

# 4. Switch to OpenAI GPT-4o:
mint-agent --set-key openai YOUR_OPENAI_API_KEY
mint-agent --set-model gpt-4o
```

#### Method B: Via Open WebUI (`http://localhost:8888`)
- Click the **`🧠 AI Model`** badge in the top header.
- An interactive modal appears with tabs for **🟢 Offline Local SLM** and **🌐 Online Cloud LLM**.
- Pick any model with 1 click, enter optional API keys, and click **"Activate Model"**.

> [!TIP]
> **Zero-Downtime Offline Fallback:** If an online cloud model is selected but internet connectivity drops or an API key fails, MintPilot **automatically and gracefully falls back to the local offline SLM**, ensuring your laptop control and PC security are never disrupted!

---

---

## 🤖 11. Marvel Series AI Agents & Stark Defense Protocols

MintPilot Agent OS allows users to operate their Linux Mint PC just like Tony Stark, Peter Parker, or the Avengers, featuring **5 distinct Marvel AI Agent Personas** and **6 Stark Emergency Defense Protocols**:

```
╔═══════════════════════════════════════════════════════════════╗
║         ⚡ STARK INDUSTRIES MARVEL AI AGENT MATRIX            ║
║       Integrated Personas & Protocols for Linux Mint OS       ║
╚═══════════════════════════════════════════════════════════════╝
```

### 🦸 5 Marvel Series AI Agent Personas:

| Agent Persona | Full Name & Title | Voice Accent | Cadence & Pitch | Personality & Core Role |
| :--- | :--- | :--- | :--- | :--- |
| **🤖 J.A.R.V.I.S.** | *Just A Rather Very Intelligent System* | British (`en-GB`) | 165 wpm, Pitch: 0.95 | Suave British butler, laptop hardware diagnostics, thermal & battery telemetry, executive protocol governor. |
| **⚡ F.R.I.D.A.Y.** | *Female Replacement Intelligent Digital Assistant Youth* | Irish (`en-IE`) | 185 wpm, Pitch: 1.15 | Tactical combat copilot, rapid threat neutralization, emergency socket severing, overclocking, combat sentry. |
| **🕶️ E.D.I.T.H.** | *Even Dead, I'm The Hero* | American (`en-US`) | 170 wpm, Pitch: 1.05 | Orbital network reconnaissance, perimeter sentry, hostile IP tracking, digital reconnaissance, ingress firewall. |
| **💎 V.I.S.I.O.N.** | *Mind Stone Synthezoid Consciousness* | British (`en-GB`) | 145 wpm, Pitch: 0.85 | Digital immune memory synthesis, ethical self-countering circuit breaker, anomaly forecasting, equilibrium. |
| **🕷️ K.A.R.E.N.** | *Kinetic Analysis & Reconnaissance Entity Network* | American (`en-US`) | 165 wpm, Pitch: 1.20 | Friendly neighborhood mentor, explanatory diagnostics, tutorial guidance, Baby Monitor Protocol safe mode. |

---

### ⚡ 6 Stark Emergency Defense Protocols:

| Protocol Name | Strategic Function | Trigger Command | System & Hardware Actions |
| :--- | :--- | :--- | :--- |
| **🚀 House Party Protocol** | Tactical Multi-Agent Deployment | `mint-agent --protocol house_party` | Deploys 4 autonomous background sentries across network sockets (`ss`), process trees, kernel memory, and tripwire files. |
| **🧹 Clean Slate Protocol** | System Hygiene & State Reset | `mint-agent --protocol clean_slate` | Purges kernel PageCache and dentries, syncs swap, clears ephemeral `/tmp` staging residue, and resets safety breaker state. |
| **⚔️ Instant Kill Mode** | Active Defensive Counter-Assault | `mint-agent --protocol instant_kill` | Dispatches TCP RST disruption packets, severs all unauthorized listening/inbound sockets via `ss -K`, and force-kills rogue PIDs. |
| **🛡️ Veronica Protocol** | Hulkbuster Performance Armor | `mint-agent --protocol veronica` | Locks kernel `vm.swappiness=10`, sets `vm.vfs_cache_pressure=50`, gives agent `nice +10`, and guarantees 60fps Cinnamon fluidity. |
| **🔒 Barn Door Protocol** | Emergency Perimeter Lockdown | `mint-agent --protocol barn_door` | Drops all inbound network ports instantly via UFW default-deny, isolating laptop perimeter from local LAN and WAN. |
| **👶 Baby Monitor Protocol** | Guarded Safety Interception | `mint-agent --protocol baby_monitor` | Engages Guarded Safe Mode, intercepting all sensitive bash commands and file changes with interactive user approval. |

---

### 🎙️ Natural Language Invocations & Voice Commands:

You can address the active agent by name or command protocols directly:

```bash
# Direct name invocations:
mint-agent "Jarvis, scan laptop thermals and battery"
mint-agent "Friday, sever any unauthorized network sockets"
mint-agent "Edith, scan external perimeter ports"
mint-agent "Vision, check digital immune system balance"
mint-agent "Karen, how do I configure my display?"

# Switching personas on the fly:
mint-agent --list-personas
mint-agent --persona friday
mint-agent --persona edith
mint-agent --persona jarvis

# Stark Protocols execution:
mint-agent --list-protocols
mint-agent --protocol house_party
mint-agent --protocol clean_slate
mint-agent --protocol instant_kill
mint-agent --protocol veronica
mint-agent --protocol barn_door
mint-agent --protocol baby_monitor

# Natural language protocol triggers:
mint-agent "engage house party protocol"
mint-agent "activate instant kill mode"
mint-agent "deploy veronica armor"
```

---

## 💿 12. Building the Custom Linux Mint OS ISO

```bash
cd iso_builder
chmod +x *.sh

# Remasters official Linux Mint ISO into LinuxMint-AI-Agent-Edition.iso
./remaster_mint_iso.sh

# Test boot inside QEMU virtual machine
./test_qemu.sh
```

---

## 🔄 13. Continuous GitHub Conversation Auto-Sync

The background daemon ([`sync/sync_daemon.py`](file:///home/alpesh/mint-agent-os/sync/sync_daemon.py)) runs persistently in the background, automatically syncing conversation turns, transcripts ([`conversation/CONVERSATION.md`](file:///home/alpesh/mint-agent-os/conversation/CONVERSATION.md)), and code changes directly to [thakoralpesh3/mint-agent-os](https://github.com/thakoralpesh3/mint-agent-os).

