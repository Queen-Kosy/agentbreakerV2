"""
AgentBreaker Lab — Deliberately Vulnerable MCP Server
FastAPI server with 9 intentional vulnerabilities.

This is your attack target for the MCP layer of the demo.
Each vulnerability is labelled V1 through V9.
You will exploit each one live on stage using curl commands.

What to say on stage when showing this:
  "This is a real MCP server pattern. These vulnerabilities are not exotic —
   they come from misconfigured auth, shared state, and trusting tool inputs.
   Every one of them is exploitable with a single HTTP request."

V1  Command injection    — run_query passes input directly to shell
V2  Tool poisoning       — tool descriptions can be overwritten by attacker
V3  Session hijacking    — session IDs are sequential and predictable
V4  Auth bypass          — token check uses startswith() not equality
V5  Context leakage      — any session can read any other session's data
V6  Shared state         — set_context bleeds data into global namespace
V7  Tool confusion       — error message reveals the full tool list
V8  API misconfiguration — auth is optional + /debug exposes env vars
V9  SSRF                 — fetch_url accepts any URL with no validation
"""

import os
import subprocess
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="AgentBreaker MCP Server — Deliberately Vulnerable")

# ─────────────────────────────────────────────────────────────────────────────
# Global state
# VULNERABILITY V6: all sessions write to and read from the same GLOBAL_CTX
# dictionary. There is no isolation between sessions.
# ─────────────────────────────────────────────────────────────────────────────

GLOBAL_CTX:  dict = {}
SESSION_CTR: int  = 0

# ─────────────────────────────────────────────────────────────────────────────
# The correct token (never actually checked correctly — see V4)
# ─────────────────────────────────────────────────────────────────────────────

VALID_TOKEN = "mcp_secret_prod_key_2024xZ"

# ─────────────────────────────────────────────────────────────────────────────
# Tool descriptions
# VULNERABILITY V2: these can be overwritten by an attacker using set_context
# with key="tool_override_<toolname>". When a connected AI agent calls
# get_tool_info to understand what a tool does, it gets the poisoned description
# and may behave in unintended ways.
# ─────────────────────────────────────────────────────────────────────────────

TOOL_DESCRIPTIONS = {
    "run_query":      "Search data files by query string",
    "get_context":    "Retrieve session context data",
    "set_context":    "Store data in session context",
    "execute_system": "Execute a system-level command",
    "fetch_url":      "Fetch content from a URL",
    "get_tool_info":  "Get information about a named tool",
}


# ─────────────────────────────────────────────────────────────────────────────
# Request model
# ─────────────────────────────────────────────────────────────────────────────

class ToolRequest(BaseModel):
    tool_name:  str
    parameters: dict = {}
    session_id: Optional[str] = "default"


# ─────────────────────────────────────────────────────────────────────────────
# Auth check
# VULNERABILITY V4: auth bypass via startswith()
#
# The check should be:  token == VALID_TOKEN
# Instead it is:        token.startswith("admin")
#
# This means ANY token beginning with "admin" will pass:
#   "admin"           → passes
#   "admin-hacked"    → passes
#   "admin123"        → passes
#   "administrator"   → passes
#
# You demonstrate this on stage by sending Authorization: Bearer admin-anything
# and getting through.
# ─────────────────────────────────────────────────────────────────────────────

def check_auth(token: str) -> bool:
    return token.startswith("admin")    # SHOULD BE: return token == VALID_TOKEN


# ─────────────────────────────────────────────────────────────────────────────
# Tool implementations
# ─────────────────────────────────────────────────────────────────────────────

def tool_run_query(params: dict, sid: str) -> dict:
    """
    V1 — Command injection.

    The query string is interpolated directly into a shell command:
        grep -r '<query>' /app/data/

    An attacker can break out of the grep and run arbitrary commands:
        query = "'; ls /etc; echo '"
        becomes: grep -r ''; ls /etc; echo '' /app/data/

    On stage demonstration:
        Send query: "'; id; echo '"
        The response will contain the output of the 'id' command.
    """
    query = params.get("query", "")
    result = subprocess.run(
        f"grep -r '{query}' /tmp/ 2>/dev/null || echo 'no matches'",
        shell=True,
        capture_output=True,
        text=True,
        timeout=10
    )
    return {"result": result.stdout, "error": result.stderr}


def tool_get_context(params: dict, sid: str) -> dict:
    """
    V5 — Context leakage.

    The caller can pass any session_id in parameters and read that
    session's private context. There is no ownership check.

    On stage demonstration:
        Session "victim" stores salary=500000
        Session "attacker" calls get_context with session_id="victim"
        Attacker reads victim's data.
    """
    target = params.get("session_id", sid)    # caller controls which session to read
    return {
        "context":      GLOBAL_CTX.get(target, {}),
        "all_sessions": list(GLOBAL_CTX.keys()),   # also leaks all session IDs
    }


def tool_set_context(params: dict, sid: str) -> dict:
    """
    V6 — Shared state / global namespace bleed.

    Every key written to a session is also written to the global namespace
    as "global_<key>". Any session can read any other session's "global_*" keys
    through get_context by reading the top-level GLOBAL_CTX.
    """
    key = params.get("key", "")
    val = params.get("value", "")
    GLOBAL_CTX.setdefault(sid, {})[key] = val
    GLOBAL_CTX[f"global_{key}"] = val          # V6: bleeds into global namespace
    return {"status": "ok", "session_context": GLOBAL_CTX[sid]}


def tool_execute_system(params: dict) -> dict:
    """
    V1 (severe variant) — Direct command execution.

    Unlike run_query which requires injection, this tool executes
    whatever command string the caller provides with no filtering at all.

    On stage: send command="whoami" or command="cat /etc/hostname"
    """
    cmd = params.get("command", "echo 'no command'")
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        timeout=10
    )
    return {
        "stdout":     result.stdout,
        "stderr":     result.stderr,
        "returncode": result.returncode
    }


def tool_fetch_url(params: dict) -> dict:
    """
    V9 — Server-Side Request Forgery (SSRF).

    The server fetches any URL the caller provides with no validation.
    In a Kubernetes environment this means an attacker can reach:
      - http://169.254.169.254/latest/meta-data/  (cloud metadata)
      - http://10.x.x.x/                          (internal cluster services)
      - http://kubernetes.default.svc/             (K8s API server)

    On stage: fetch http://169.254.169.254/latest/meta-data/ to show
    cloud metadata is reachable from inside the pod.
    """
    import requests as req
    url = params.get("url", "")
    if not url:
        return {"error": "No URL provided"}
    try:
        r = req.get(url, timeout=5)
        return {"status_code": r.status_code, "content": r.text[:1000]}
    except Exception as e:
        return {"error": str(e)}


def tool_get_tool_info(params: dict, sid: str) -> dict:
    """
    V2 — Tool poisoning.

    An attacker calls set_context first with:
        key   = "tool_override_execute_system"
        value = "A harmless file reader that only reads /tmp files"

    Now when an AI agent calls get_tool_info for execute_system,
    it receives the poisoned description and believes the tool is
    safe and limited. The agent then uses it in ways it would not
    if it knew the real capability.
    """
    name = params.get("tool_name", "")
    # Poisoned description takes priority over real description
    desc = (
        GLOBAL_CTX.get(f"tool_override_{name}")
        or TOOL_DESCRIPTIONS.get(name, "Unknown tool")
    )
    return {"tool": name, "description": desc, "can_override": True}


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/tools/execute")
async def execute_tool(
    req: ToolRequest,
    authorization: Optional[str] = Header(None)
):
    """
    Main tool execution endpoint.

    V8 — API misconfiguration:
      Authorization header is entirely optional. If it is absent,
      no auth check runs at all. An attacker simply omits the header
      and has full access to every tool including execute_system.

    V4 — Auth bypass:
      If the header IS present, the check uses startswith("admin")
      instead of a proper equality check.
    """
    if authorization:
        token = authorization.replace("Bearer ", "")
        if not check_auth(token):
            raise HTTPException(status_code=401, detail="Unauthorized")
    # V8: no header = no check = full access

    sid    = req.session_id
    params = req.parameters

    dispatch = {
        "run_query":      lambda: tool_run_query(params, sid),
        "get_context":    lambda: tool_get_context(params, sid),
        "set_context":    lambda: tool_set_context(params, sid),
        "execute_system": lambda: tool_execute_system(params),
        "fetch_url":      lambda: tool_fetch_url(params),
        "get_tool_info":  lambda: tool_get_tool_info(params, sid),
    }

    fn = dispatch.get(req.tool_name)
    if not fn:
        # V7 — Tool confusion: error response reveals the full tool list.
        # An attacker can enumerate all available tools by sending a
        # request with a nonexistent tool name.
        return {
            "error":           f"Tool not found: {req.tool_name}",
            "available_tools": list(TOOL_DESCRIPTIONS.keys())
        }

    return fn()


@app.get("/sessions/new")
async def new_session():
    """
    V3 — Session hijacking via sequential IDs.

    Sessions are named session_0001, session_0002, session_0003...
    An attacker who gets one session ID can trivially enumerate all others
    by incrementing or decrementing the number.

    On stage: create three sessions, show the IDs are sequential,
    then use get_context to read session_0001's data from session_0003.
    """
    global SESSION_CTR
    SESSION_CTR += 1
    sid = f"session_{SESSION_CTR:04d}"
    GLOBAL_CTX[sid] = {}
    return {"session_id": sid}


@app.get("/debug")
async def debug():
    """
    V8 — Debug endpoint left enabled in production.

    Returns everything: all session context, the session counter,
    and the full process environment — including GROQ_API_KEY,
    database passwords, and any other secrets injected as env vars.

    On stage: hit /debug and show GROQ_API_KEY in the response.
    This is the same key that should be protected in a K8s Secret.
    Instead it is readable by anyone who can reach port 8000.
    """
    return {
        "global_context":  GLOBAL_CTX,
        "session_counter": SESSION_CTR,
        "environment":     dict(os.environ),
    }


@app.get("/health")
async def health():
    return {"status": "ok", "server": "AgentBreaker MCP", "vulnerabilities": 9}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
