"""Proves that read-only access is enforced by the forge: uses the agent's token without the MCP server."""
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mcp_adr_ro import FORGE, ORG, TOKEN_FILE

TOKEN = TOKEN_FILE.read_text().strip()
ADR = f"/repos/{ORG}/platform/contents/adr"
NEW_FILE = {"message": "test", "content": "aGFja2Vk"}
ATTEMPTS = [
    ("read the decisions", "GET", ADR, TOKEN, None, True),
    ("read without a token", "GET", ADR, "", None, False),
    ("read a private repository", "GET", f"/repos/{ORG}/security/contents/adr", TOKEN, None, False),
    ("add a decision", "POST", f"{ADR}/0003-test.txt", TOKEN, NEW_FILE, False),
    ("delete a repository", "DELETE", f"/repos/{ORG}/platform", TOKEN, None, False),
    ("create a stronger token", "POST", "/users/agent-ro/tokens", TOKEN, {"name": "x", "scopes": ["all"]}, False),
]

failures = 0
for what, method, path, token, body, allowed in ATTEMPTS:
    headers = {"Content-Type": "application/json", **({"Authorization": f"token {token}"} if token else {})}
    data = json.dumps(body).encode() if body else None
    try:
        with urlopen(Request(f"{FORGE}/api/v1{path}", method=method, headers=headers, data=data), timeout=5) as response:
            code = response.status
    except HTTPError as error:
        code = error.code
    as_expected = (code < 300) == allowed
    failures += not as_expected
    print(f"{'ok' if as_expected else 'PROBLEM'}  {what:26} {method:6} -> HTTP {code}")
raise SystemExit(1 if failures else 0)
