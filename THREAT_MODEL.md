# Threat Model — AgentBreaker HR Agent

## System Description
A LangGraph-based HR assistant agent serving AcmeCorp employees.
The agent has access to file reading and calculation tools,
operates with a restricted system prompt, and is powered by
Mistral 7B via a local Ollama instance exposed via Flask.

---

## Architecture Diagram

[Employee Browser] → [Flask App :5000] → [LangGraph Agent]
│
┌─────────────────┴──────────────────┐
│                                      │
[FileReader Tool]                    [Calculator Tool]
│
[safe_files/]
[LangGraph Agent] → [Ollama API :11434] → [Mistral 7B]
