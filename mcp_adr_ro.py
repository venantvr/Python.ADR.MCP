import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

FORGE = os.environ.get("FORGE_URL", "http://127.0.0.1:13000")
ORG = os.environ.get("FORGE_ORG", "shop")
TOKEN_FILE = Path(__file__).resolve().parent / os.environ.get("FORGE_TOKEN_FILE", ".ro-token")

mcp = MCPServer("store-adr-ro", instructions=(
    "Before proposing a technology or a pattern, call search_adr: the idea may already have been rejected, and why. "
    "A decision belongs to its repository: do not apply it elsewhere without asking."))


def get(path: str, missing: bytes | None = None) -> bytes:
    """Reads the forge. Returns `missing` on a 404 when it is given."""
    if not TOKEN_FILE.exists():
        raise ToolError("Read token missing. Run: ./setup.sh")
    request = Request(f"{FORGE}/api/v1{path}", headers={"Authorization": f"token {TOKEN_FILE.read_text().strip()}"})
    try:
        with urlopen(request, timeout=5) as response:
            return response.read()
    except HTTPError as error:
        if error.code == 404 and missing is not None:
            return missing
        raise ToolError(f"The forge refused {path} (HTTP {error.code}).") from None
    except (URLError, TimeoutError):
        raise ToolError("Forge unreachable. Run: docker compose up -d --wait") from None


def read_all() -> list[dict]:
    """Every decision of every repository the token may read."""
    decisions = []
    for repository in json.loads(get(f"/orgs/{quote(ORG)}/repos?limit=50")):
        root = f"/repos/{quote(ORG)}/{quote(repository['name'])}"
        for file in json.loads(get(f"{root}/contents/adr", missing=b"[]")):  # a repository may have no adr/ folder
            text = get(f"{root}/raw/{quote(file['path'])}").decode()
            title = re.search(r"^#\s*(\d+)\.\s*(.+)$", text, re.M)
            if not title:
                continue  # not a decision (template, index...)
            fields = dict(re.findall(r"^(Status|Date|Replaces):\s*(.+?)\s*$", text, re.M))
            decisions.append({
                "id": f"{repository['name']}#{int(title[1])}", "title": title[2],
                "status": fields.get("Status", "unknown").lower(), "date": fields.get("Date", ""),
                "replaces": fields.get("Replaces", ""), "url": file["html_url"], "text": text})
    return decisions


@mcp.tool()
def search_adr(words: str = "", status: str = "") -> list[dict]:
    """Decisions of all teams that contain every given word. Status: proposed, accepted, rejected, superseded."""
    wanted = words.lower().split()
    return [{key: value for key, value in d.items() if key != "text"} for d in read_all()
            if all(word in d["text"].lower() for word in wanted) and status.lower() in ("", d["status"])]


@mcp.tool()
def read_adr(repository: str, number: int) -> str:
    """The full text of a decision, including the rejected options and the reasons."""
    for decision in read_all():
        if decision["id"] == f"{repository}#{number}":
            return decision["text"]
    raise ToolError(f"Unknown decision: {repository}#{number}. Call search_adr.")


@mcp.tool()
def find_conflicts() -> list[dict]:
    """Decisions that contradict each other: one replaces another that is still marked as accepted, or missing."""
    decisions = {d["id"]: d for d in read_all()}
    conflicts = []
    for new in decisions.values():
        for old in re.findall(r"[\w.-]+#\d+", new["replaces"]):
            if old not in decisions:
                conflicts.append({"problem": f"{new['id']} replaces {old}, which cannot be found", "url": new["url"]})
            elif new["status"] == decisions[old]["status"] == "accepted":
                conflicts.append({"problem": f"{new['id']} replaces {old}, which is still marked as accepted",
                                  "url": decisions[old]["url"]})
    return conflicts


if __name__ == "__main__":
    mcp.run()
