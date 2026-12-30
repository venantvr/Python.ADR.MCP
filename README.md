# Decision registry across teams

An MCP server that tells the agent **what the teams have already decided, and above all what they have rejected**.

The agent suggests using Kafka for card approval. It is a reasonable idea. The Payment team tried it, measured 4% of abandoned carts, and rejected it. The reason is written in an ADR (*Architecture Decision Record*), in a repository the agent does not have open.

## Start

```bash
./setup.sh                  # starts Gitea, a real Git forge, with one repository per team and installs the server
.venv/bin/python demo.py    # plays the agent, scene by scene
```

You need Docker and Python 3.10 or later. Port used: `127.0.0.1:13000`. To stop and erase everything: `docker compose down -v`.

Then open this folder with Claude Code (`.mcp.json`) or VS Code (`.vscode/mcp.json`) and ask:

- *Has anyone already looked at Kafka? What was decided?*
- *Why did Sales reject event sourcing?*
- *Do some of our decisions contradict each other?*

Excerpt of `demo.py`:

```text
Has anyone already discussed Kafka?
  call     : search_adr({'words': 'kafka'})
  {
    "id": "payment#2",
    "title": "Use Kafka to request card approval",
    "status": "rejected",
    "date": "2026-02-12",
    "replaces": "",
    "url": "http://127.0.0.1:13000/shop/payment/src/branch/main/adr/0002-kafka-for-card-approval.txt"
  }
  {
    "id": "platform#2",
    "title": "Services exchange domain events",
    "status": "accepted",
    "date": "2026-01-20",
    "replaces": "platform#1",
    "url": "http://127.0.0.1:13000/shop/platform/src/branch/main/adr/0002-domain-events.txt"
  }
  remember : Another team already ruled the idea out for card approval. Without this registry, the agent would propose it again.
```

## How it works

```mermaid
flowchart LR
  teams["Each team writes<br/>in its own repository"] --> forge[("Git forge")] -->|"read token"| mcp["MCP server"] --> agent["Agent"]
  forge --> ci["check_ci.py<br/>blocks if two decisions disagree"]
```

| Tool | Use |
| --- | --- |
| `search_adr` | Decisions of all teams that contain every given word. Status: proposed, accepted, rejected, superseded. |
| `read_adr` | The full text of a decision, including the rejected options and the reasons. |
| `find_conflicts` | Decisions that contradict each other: one replaces another that is still marked as accepted, or missing. |

Everything is in [`mcp_adr_ro.py`](mcp_adr_ro.py). The data is fictional: a small online shop.

## Who guarantees read-only access?

The forge. The agent has its own account, and its token carries only `read:repository` and `read:organization`. Writes are refused by Gitea, and the private `security` repository does not even appear. `setup.sh` stores the token in `.ro-token`, readable by you only and ignored by Git.

```bash
.venv/bin/python check_lock.py    # tries to write without going through the MCP server
```

A sentence such as “you must not write” in a prompt guarantees nothing. And read only does not mean harmless, because whatever is read is sent to an LLM:

| Risk | Here | Answer |
| --- | --- | --- |
| Information disclosure | A decision describes a weakness that is still open | It goes into a private repository, invisible to the agent's account |
| Spoofing | Someone steals the token | It only reads. Never reuse a personal token |
| Prompt injection | An order hidden in a decision | Decisions go through a review. The agent still has to treat them as data |

## The gate stays in CI

```bash
.venv/bin/python check_ci.py   # code 1: platform#2 replaces platform#1, which is still marked as accepted
```

A decision that replaces another one must also change the status of the old one. Otherwise the agent finds two valid answers.

The MCP server **advises**, and an agent may ignore advice. `check_ci.py` **blocks**: run it in the CI of every repository.

## Use it for real

Set `FORGE_URL`, `FORGE_ORG` and `FORGE_TOKEN_FILE` for a Gitea or Forgejo forge. For GitHub or GitLab, adapt the paths in `read_all()`. Each decision is a text file in `adr/`, with the title and the fields shown in `init/adr/`.

**Do not install it if** all your decisions are in the repository the agent is working in: it can read the `adr/` folder by itself.

## Limits

- The search looks for words, not for meaning: “message bus” does not find “Kafka”.
- Everything is read again on each call. That is fine for a few dozen decisions. Beyond that, add a cache.
- A decision belongs to its context. What Payment rejected may suit Shipping.

---

Same family: [EventCatalog](https://github.com/venantvr/Python.EventCatalog.MCP) · [ReadModel](https://github.com/venantvr/Python.ReadModel.MCP) · [ContextMap](https://github.com/venantvr/Python.ContextMap.MCP) · [Ownership](https://github.com/venantvr/Python.Ownership.MCP) · [Glossary](https://github.com/venantvr/Python.Glossary.MCP) · [Coupling](https://github.com/venantvr/Python.Coupling.MCP)

Teaching code, with the passwords and tokens of a local demonstration. Not production-ready.
