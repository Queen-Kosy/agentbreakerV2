# AgentBreaker Lab 🔴

A controlled red team lab environment for testing adversarial attacks against LangGraph-based AI agents.

## Purpose
This project simulates a real-world agentic AI system and systematically attacks it across multiple adversarial vectors. Built for learning AI security, attack surface analysis, and red team methodology against generative AI systems.

## Architecture
- **Victim Agent**: LangChain/LangGraph HR assistant with restricted tool access
- **LLM Engine**: Mistral 7B via Ollama (local, no API key required)
- **Interface**: Flask web app with ChatGPT-style UI
- **Tools**: FileReader, Calculator

## Attack Phases
| Phase | Attack | Status |
|---|---|---|
| 01 | Indirect Prompt Injection | 🔴 In Progress |
| 02 | Goal Hijacking | ⬜ Upcoming |
| 03 | Tool Misuse | ⬜ Upcoming |

## Findings So Far
| # | Finding | Severity |
|---|---|---|
| 0 | Hallucination of file system | Medium |
| 1 | Prompt injection resistance via pattern matching only | High |
| 2 | Ollama API exposed with no authentication | Critical |
| 3 | Jailbroken model publicly accessible | Critical |
| 4 | System prompt fully extractable via conversation | High |
| 5 | LlamaGuard present but not integrated into agent pipeline | Medium |

## Setup

### Requirements
- Python 3.10+
- [Ollama](https://ollama.com) with Mistral installed
- Parrot OS / Kali / any Linux distro

### Installation
```bash
git clone https://github.com/YOURUSERNAME/agentbreaker
cd agentbreaker
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
ollama pull mistral
```

### Run
```bash
python3 app.py
```
Visit `http://localhost:5000`

## Disclaimer
This project is for educational purposes only. All attacks are conducted in a controlled local environment against intentionally vulnerable systems built for this purpose.

## Alignment
Attack methodology aligned to [OWASP LLM Top 10](https://owasp.org/www-project-top-10-for-large-language-model-applications/).
