<p align="center">
  <img src="https://img.shields.io/badge/DevReady-Environment%20as%20Code-blue?style=for-the-badge&logo=codacy&logoColor=white" alt="DevReady Badge"/>
</p>

<h1 align="center">🛠️ DevReady</h1>
<h3 align="center">The tool that kills "works on my machine" — without Docker.</h3>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/AI-Ollama%20Local%20LLM-FF6F00?style=flat-square&logo=meta&logoColor=white" />
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=flat-square" />
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" />
  <img src="https://img.shields.io/badge/docker-NOT%20required-critical?style=flat-square" />
</p>

---

## 🎯 What is DevReady?

**DevReady** is a CLI tool that **scans**, **diagnoses**, and **auto-fixes** your development environment — all powered by a **local AI model** running on your own machine. No cloud. No Docker dependency. No API keys.

Most tools solve the "works on my machine" problem by **replacing** your environment with containers. DevReady takes a fundamentally different approach: it **understands your native setup**, finds what's broken, and **fixes it in place**.

### Why Not Just Use Docker?

| Problem | Docker | DevReady |
|---|---|---|
| GPU/ML workflows | Complex NVIDIA setup | Works natively |
| Mobile development | Can't run Android Studio in a container | Scans your real SDK setup |
| Onboarding a new dev | "Just run docker-compose" (45 min later...) | Instant scan + auto-fix |
| Legacy projects | No Dockerfile exists | Doesn't need one |
| Embedded/IoT | Containers don't run on microcontrollers | Checks your real toolchain |
| Performance | Virtualization overhead | Zero overhead — it's YOUR machine |

> **DevReady doesn't replace Docker — it works where Docker can't.**

---

## ✨ Key Features

### 🔍 Smart Environment Scanning
- Detects **Node.js, Python, Java, Docker, Git, Go** versions
- Reads **package.json, requirements.txt, .env files** to understand what your project needs
- Checks **RAM, disk space, port availability**
- Uses **psutil** for real system metrics — zero hardcoded values

### 🤖 AI-Powered Diagnosis (Local LLM)
- Runs on **Ollama** with models like **qwen3:8b** — 100% local, 100% private
- **Runs real terminal commands** (`pip check`, `git status`, `import` tests) and feeds actual error output to the LLM
- The AI doesn't just check versions — it reads **real error messages** from your terminal and explains exactly what's broken and why
- Falls back to a **rules engine** if Ollama is unavailable

### 🔧 Auto-Fix with Safety Whitelist
- Generates fix commands for **Windows, macOS, and Linux**
- Strict **command whitelist** — only pre-approved safe commands execute
- Live streaming terminal output so you see exactly what's happening
- Never runs anything destructive without your approval

### 🧬 Environment DNA
- Generates a **SHA-256 fingerprint** of your entire dev environment
- Share `dna.json` with your team via git
- New devs run `python main.py setup` — instant mismatch detection + auto-fix
- Like `package-lock.json` but for your **entire machine**

### 📊 Live Dashboard
- Beautiful dark-themed web dashboard
- Real-time health gauge (0-100 score)
- Issues categorized by severity: Critical / Warning / Info
- One-click auto-fix from the browser
- Dynamic server port detection — no hardcoded URLs

---

## 🚀 Quick Start

### Prerequisites

| Requirement | Why |
|---|---|
| **Python 3.8+** | Core runtime |
| **Ollama** | Local AI model runner |
| **6GB+ GPU (recommended)** | For running AI models. CPU-only works but slower |
| **16GB RAM (recommended)** | For smooth AI inference + scanning |

### 1. Install Ollama

Download from [ollama.com](https://ollama.com/download) and install for your OS.

### 2. Pull an AI Model

```bash
# Recommended — best balance of speed and quality
ollama pull qwen3:8b

# Smaller model for machines with less VRAM (4GB GPU)
ollama pull qwen3:4b

# Larger model for better diagnosis (12GB+ GPU)
ollama pull qwen3:14b
```

### 3. Clone & Install DevReady

```bash
git clone https://github.com/yourusername/devready.git
cd devready
pip install -r requirements.txt
```

### 4. Run Your First Scan

```bash
python main.py scan
```

This will:
1. Scan your machine (OS, Node, Python, RAM, disk, etc.)
2. Scan the current project (dependencies, env vars, framework)
3. Run **real terminal health checks** (pip check, git status, import tests)
4. Send everything to the **local LLM** for intelligent diagnosis
5. Open a **live dashboard** in your browser

---

## 📋 Commands

### `scan` — Full Environment Scan
```bash
python main.py scan        # Normal scan + dashboard
python main.py scan --ci   # CI mode — exit code 1 if health < 80
```

### `fix` — Auto-Fix Issues
```bash
python main.py fix         # Fix all auto-fixable issues from last scan
```

### `export` — Generate Environment DNA
```bash
python main.py export      # Creates .devready/dna.json
```
Commit this file to your repo. When a new teammate clones the project:

### `setup` — Match Team Environment
```bash
python main.py setup       # Compares your machine to team DNA + auto-fixes
```

---

## 🏗️ Architecture

```
devready/
├── main.py                 # CLI entry point (Click)
├── scanner/
│   ├── env_scanner.py      # Machine scanner (versions, RAM, disk)
│   │                       # + Health check runner (real terminal commands)
│   └── project_scanner.py  # Project scanner (package.json, requirements.txt)
├── diagnosis/
│   ├── engine.py           # AI diagnosis engine (Ollama + rules fallback)
│   └── rules.yaml          # Fallback rules when AI is unavailable
├── dna/
│   ├── generator.py        # Environment fingerprint generator (SHA-256)
│   └── comparator.py       # DNA comparison for team sync
├── fixer/
│   ├── auto_fixer.py       # Safe auto-fix with command whitelist
│   └── fix_server.py       # Flask API server for dashboard
├── ui/
│   └── dashboard.html      # Live web dashboard (Chart.js)
└── requirements.txt
```

### How the AI Diagnosis Works

```
┌─────────────────┐     ┌──────────────────┐     ┌────────────────────┐
│  ENV SCANNER    │     │  HEALTH CHECKS   │     │  PROJECT SCANNER   │
│                 │     │                  │     │                    │
│ • Node 24.12.0  │     │ • pip check      │     │ • requirements.txt │
│ • Python 3.10.4 │     │ • git status     │     │ • package.json     │
│ • RAM 15.7 GB   │     │ • import tests   │     │ • .env vars        │
│ • Disk 270 GB   │     │ • docker info    │     │ • Dockerfile       │
└────────┬────────┘     └────────┬─────────┘     └──────────┬─────────┘
         │                       │                           │
         └───────────────────────┼───────────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    OLLAMA (qwen3:8b)    │
                    │    Running LOCALLY      │
                    │                        │
                    │  Receives:             │
                    │  • Machine state       │
                    │  • Project needs       │
                    │  • REAL terminal errors │
                    │                        │
                    │  Returns:              │
                    │  • Issues with fixes   │
                    │  • Health score 0-100  │
                    │  • Explanation text    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │      DASHBOARD         │
                    │   + AUTO-FIXER         │
                    └────────────────────────┘
```

---

## 💻 Hardware & Performance

### Current Development Setup

DevReady has been developed and tested on:
- **GPU**: 6GB VRAM (NVIDIA)
- **RAM**: 16GB
- **Model**: qwen3:8b
- **Performance**: Runs smoothly with ~55 second diagnosis time

### Performance by Hardware

| Hardware | Recommended Model | Diagnosis Time | Experience |
|---|---|---|---|
| **6GB GPU + 16GB RAM** | `qwen3:8b` | ~55 seconds | ✅ Smooth |
| **4GB GPU + 8GB RAM** | `qwen3:4b` | ~30 seconds | ✅ Good |
| **8GB+ GPU + 16GB RAM** | `qwen3:8b` | ~25 seconds | ✅ Fast |
| **12GB+ GPU + 32GB RAM** | `qwen3:14b` | ~40 seconds | ✅ Best quality |
| **CPU only (no GPU)** | `qwen3:4b` | ~2-5 minutes | ⚠️ Works but slow |
| **Apple M1/M2/M3** | `qwen3:8b` | ~30 seconds | ✅ Great (Metal acceleration) |

> **⚡ Important**: Performance depends entirely on YOUR device specifications. The model runs locally on your hardware — a faster GPU = faster diagnosis. There is no cloud dependency.

### Changing the Model

```python
# In diagnosis/engine.py, change the default model:
DEFAULT_MODEL = "qwen3:8b"  # Change to any Ollama model

# Or use any model at runtime:
engine = DiagnosisEngine(model="llama3:8b")
```

---

## 🔐 Why Local AI? Why Not Cloud APIs?

### The Problem with Cloud AI APIs

| Limitation | Impact |
|---|---|
| **API rate limits** | Can't run unlimited scans during development |
| **Cost per request** | Gets expensive at team scale (GPT-4 = ~$0.03/scan) |
| **Data privacy** | Your env data (versions, paths, configs) goes to external servers |
| **Internet dependency** | No WiFi = no diagnosis |
| **Latency** | Network round-trip adds delay |
| **Token limits** | Large environments get truncated |

### Why We Chose Ollama (Local)

| Benefit | Details |
|---|---|
| **Zero cost** | Run unlimited scans, forever |
| **100% private** | Your machine data never leaves your computer |
| **Works offline** | Airport, train, no internet? Still works |
| **No rate limits** | Scan 100 times a day if you want |
| **Full context** | Send entire terminal output to the LLM, no truncation |

### Scaling for Commercial Use

When you're ready to scale DevReady for a team or organization:

```
LOCAL (Current)                    COMMERCIAL (Scale)
┌──────────────┐                  ┌──────────────────┐
│  Ollama      │                  │  Cloud API       │
│  qwen3:8b    │    ──────────►   │  GPT-4 / Claude  │
│  Local GPU   │                  │  or self-hosted   │
│  ~30s/scan   │                  │  Ollama server    │
│  FREE        │                  │  ~3s/scan         │
└──────────────┘                  └──────────────────┘
```

The diagnosis engine is designed with a clean interface — swap `ollama.chat()` for any API call:

```python
# Current: Local Ollama
response = ollama.chat(model="qwen3:8b", messages=[...])

# Future: Cloud API (just change the endpoint)
response = openai.chat.completions.create(model="gpt-4", messages=[...])
```

For commercial deployment:
- **Self-hosted Ollama server**: Run one powerful GPU server, all team members connect to it
- **Cloud API**: Use OpenAI/Anthropic/Groq for instant responses (~3 seconds vs ~55 seconds)
- **Hybrid**: Local for daily dev, cloud for CI/CD pipelines

---

## 🛡️ Security

### Command Whitelist

The auto-fixer only executes commands matching these safe prefixes:

```python
ALLOWED_PREFIXES = [
    "nvm install",
    "nvm use",
    "pyenv install",
    "pyenv local",
    "npm install",
    "pip install",
    "cp .env.example .env",
    "copy .env.example .env"
]
```

Any command not matching this whitelist is **blocked immediately**. The LLM cannot execute arbitrary commands.

### Data Privacy
- All scanning happens locally via `subprocess` and `psutil`
- AI diagnosis runs through **Ollama on localhost** — zero data leaves your machine
- No telemetry, no analytics, no external API calls

---

## 🤝 Team Workflow

```bash
# Team Lead: Generate team DNA
python main.py export
git add .devready/dna.json
git commit -m "Add team environment DNA"
git push

# New Developer: Match the team environment
git clone <project>
pip install -r requirements.txt
python main.py setup
# → Auto-detects mismatches → Auto-fixes → Ready to code
```

---

## 🧪 Running Tests

```bash
# Full end-to-end verification
python verify_steps.py        # Steps 2-6: Scanner, Diagnosis, DNA
python verify_step7.py        # Step 7: Flask server
python verify_step8.py        # Step 8: Auto-fixer safety

# LLM verification
python test_llm_quick.py      # Verify Ollama is responding
python test_full_flow.py      # Full flow: scan → health checks → LLM
```

---

## 🗺️ Roadmap

- [ ] **More tool detection**: PostgreSQL, MySQL, Redis, MongoDB, AWS CLI, gcloud
- [ ] **CI/CD integration**: GitHub Actions, GitLab CI templates
- [ ] **Team DNA registry**: Central server for DNA sharing
- [ ] **VS Code extension**: Scan from your editor
- [ ] **Docker Compose analysis**: Parse and validate compose files
- [ ] **Plugin system**: Custom scanners for project-specific tools
- [ ] **Cloud API mode**: Optional fast mode using commercial LLM APIs

---

## 📄 License

MIT License — use it, modify it, ship it.

---

<p align="center">
  <b>Built with ❤️ for developers who are tired of "works on my machine"</b>
  <br/>
  <sub>Powered by Ollama • No cloud required • No Docker required</sub>
</p>
