"""Fills the forge: one organization, one repository per team, their decisions in adr/. Can be run again safely."""
import base64
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

FORGE = os.environ.get("FORGE_URL", "http://127.0.0.1:13000")
ORG = "shop"
PRIVATE = {"security"}  # its decisions describe weaknesses: the agent must not read them


def post(path: str, body: dict) -> None:
    request = Request(f"{FORGE}/api/v1{path}", data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "Authorization": f"token {os.environ['ADMIN_TOKEN']}"})
    try:
        urlopen(request, timeout=20).close()
    except HTTPError as error:
        if error.code not in (409, 422):  # already there
            raise SystemExit(f"{path}: HTTP {error.code} {error.read().decode()[:200]}")


post("/orgs", {"username": ORG})
for folder in sorted((Path(__file__).parent / "adr").iterdir()):
    post(f"/orgs/{ORG}/repos", {"name": folder.name, "private": folder.name in PRIVATE,
                                "auto_init": True, "default_branch": "main"})
    for file in sorted(folder.iterdir()):
        post(f"/repos/{ORG}/{folder.name}/contents/adr/{file.name}", {
            "message": f"Add {file.stem}", "content": base64.b64encode(file.read_bytes()).decode()})
print("Forge filled.")
