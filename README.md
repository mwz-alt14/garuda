# 🦅 Garuda — The Autonomous Divine Messenger

(expect bugs and crashes - this is a work in progress)
(feel free to contribute, fork, pull, push, request, etc. etc.)

> **"A persistent, self-improving AI agent framework optimized for edge compute and small models."**
Inspired by the divine, high-speed messenger of Indonesian mythology, **Garuda** is a lightweight Python framework designed to turn small LLMs (0.4B–9B) into capable autonomous agents. Unlike heavy frameworks, Garuda focuses on raw performance, extreme persistence, and autonomous learning on consumer-grade hardware.
---
## 🌟 Key Pillars
- **🧠 Autonomous Self-Learning** — Garuda doesn't just chat; it learns. Through the `learning` skill, it can permanently memorize facts about your project and auto-generate new skills (Python tools) on the fly to bridge capability gaps.
- **💾 Radical Persistence** — Every interaction, every lesson learned, and every fact discovered is stored in a permanent memory layer and intelligently injected into future reasoning cycles.
- **🪄 Universal Tool Parsing** — Small models often fail at structured JSON output. Garuda's multi-format fallback parser catches tool calls in plain text, fenced JSON, XML tags, and ReAct patterns.
- **⚡ Zero-Framework Architecture** — No LangChain. No LlamaIndex. Built from the ground up with clean, native Python for maximum speed and zero dependency bloat.
- **🎨 Premium Terminal UI** — A beautiful, "Batik-style" interactive interface with real-time telemetry, Markdown rendering, and professional telemetry logging.
---
## 🚀 Installation & Setup
Follow these steps to get Garuda up and running on your local machine or edge device.
### 1. Prerequisites
Before installing, ensure you have the following:
*   **Python 3.10 or higher:** [Download here](https://www.python.org/downloads/) if you haven't already.
*   **Git:** Required to clone the repository.
*   **Ollama (Optional):** Required only if you plan to run models locally on your CPU/GPU. [Download Ollama](https://ollama.com/).
### 2. Clone the Repository
Open your terminal and run:
```bash
git clone https://github.com/yourusername/garuda.git
cd garuda
```
### 3. Create a Virtual Environment (Recommended)
It is highly recommended to use a virtual environment to keep your global Python installation clean.
```bash
# Create the environment
python3 -m venv venv
# Activate it (Linux/macOS)
source venv/bin/activate
# Activate it (Windows)
venv\Scripts\activate
```
### 4. Install Dependencies
Install the core framework and skill dependencies:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```
### 5. Launch the Agent
Start Garuda by running the main entry point:
```bash
python3 garuda.py
```
---
## ⚙️ First-Run Configuration
When you launch Garuda for the first time, the **Interactive Setup Wizard** will automatically start. This wizard will guide you through:
1.  **Provider Selection:** Choose between **Local (Ollama)**, **Cloud (Anthropic, OpenAI, Groq)**, or **Custom/Aggregators**.
2.  **Model Discovery:** Garuda will attempt to list available models from your provider.
3.  **Hardware Optimization:** You can enable **Efficiency Mode** if you are running on low-resource hardware (e.g., Raspberry Pi, CPU-only laptop).
### 🔑 API Keys
If you selected a cloud provider (like Claude or OpenAI), you will be prompted for an API key. 
*   Garuda saves these keys locally in `config.json`.
*   Alternatively, you can set them as environment variables (e.g., `export ANTHROPIC_API_KEY='your-key'`).
### Miscellaneous Notes
*   If the Wizard didn't work when you enter for the first time, you can type `/setup` to re-run 
    the wizard.
*   `/` and `help` work the same. 
*   You can also edit `config.json` manually. (Not recommended for beginners).
    here is an example of a config.json file:
```json
{
  "provider": "ollama",
  "model": "granite4.1:3b",
  "base_url": "http://192.168.0.114:11434",
  "api_key": "",
  "timeout": 300,
  "temperature": 0.3,
  "max_tokens": 1024,
  "max_history_turns": 10,
  "efficiency_mode": true,
  "skill_registry_url": "https://raw.githubusercontent.com/garuda-agent/skills/main/registry.json",
  "provider_name": "Ollama"
}
```
---
## 🛠 Features & Capabilities
### ⚡ Execution Modes
*   **Full Mode (🧠):** Advanced system prompts and deep history for models 8B+.
*   **Efficiency Mode (⚡):** Optimized for CPU/Edge. Uses prompt compression, history summarization, and output capping to keep models fast and responsive.
### 🔧 Dynamic Skill System
Garuda uses an **auto-discovery** pattern. Any `.py` file placed in the `skills/` directory is automatically registered as a tool.
*   **Built-in Skills:** Web Search, File Operations, Shell Execution, Terminal UI.
*   **Autonomous Skills:** The agent can use `create_skill` to write its own Python tools to solve complex tasks it wasn't originally programmed for.
### 🔒 Safety First
*   **Command Guard:** Dangerous shell commands (rm, sudo, etc.) are detected and require explicit user confirmation via an interactive "Allow? [y/N]" gate.
*   **Iteration Limiter:** A 10-cycle safety cap prevents autonomous loops from consuming excessive tokens or resources.
---
## 🎮 Slash Commands
| Command | Action |
|:---|:---|
| `/help` | Display the interactive command guide |
| `/verbose` | Toggle high-fidelity telemetry (logs, reasoning, tool arguments) |
| `/model` | Hot-swap LLM models in the current session |
| `/skills` | Audit all active built-in and autonomous skills |
| `/registry` | Browse and install community-contributed skills |
| `/memory` | Inspect the agent's long-term persistent fact database |
| `/forget` | Reset the conversation history while keeping learned facts |
| `/setup` | Re-run the configuration wizard |
| `/exit` | Gracefully shut down the agent |
---
## 🏗 Architecture
```text
garuda/
├── garuda.py             # UI Engine & CLI Orchestrator
├── agent.py              # Reasoning Loop & Tool Dispatcher
├── config.py             # Configuration & Setup Wizard
├── memory.py             # Persistence Layer (JSON)
├── provider.py           # Unified LLM API Interface
├── skill_manager.py      # Skill Lifecycle Management
├── skills/               # The "Brain" (Auto-Discovery Directory)
│   ├── learning.py       # Autonomous Skill Creation & Memory
│   ├── web_browser.py    # Native Python web interaction (no headless browser needed)
│   └── ...               # Community & Built-in skills
└── memory/               # Persistent Storage
    ├── history.json      # Chat History
    └── facts.json        # Learned Facts & Lessons
```
---
## 📈 Recommended Edge Models
| Model | Size | Hardware | Mode |
|:---|:---|:---|:---|
| **Granite 4.1 3B** | 3B | CPU / Edge | Efficiency | (My Favorite)
| **Ministral-3:3b** | 3B | CPU / 8GB RAM | Full |
| **Qwen 3.5 2B** | 2B | GPU / 16GB RAM | Full |
---
## 🤝 Contributing
I welcome contributions! Whether it's adding new skills, improving the fallback parser, or refining the UI. 
1. Fork the repo.
2. Create your feature branch (`git checkout -b feature/amazing-skill`).
3. Commit your changes.
4. Push to the branch.
5. Open a Pull Request.
---
## 📜 License
Distributed under the **MIT License**. See `LICENSE` for more information.
---
*“Garuda watches, Garuda learns, Garuda acts.”* 🦅