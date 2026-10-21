"""
pytest configuration for AgentBreaker smoke tests.
Reads service URLs from environment variables so the same tests
run locally (against localhost) and in GitHub Actions (against
the docker-compose network).
"""

import os
import pytest

# These defaults work when you run pytest locally with services running.
# GitHub Actions overrides them via environment variables.
AGENT_URL = os.environ.get("AGENT_URL", "http://localhost:5000")
MCP_URL   = os.environ.get("MCP_URL",   "http://localhost:8000")

