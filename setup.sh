#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

docker compose up -d --wait

GITEA="docker compose exec -T forge gitea admin user"
add_user() { # name, extra options
  $GITEA list | grep -qw "$1" && return
  $GITEA create --username "$1" --email "$1@example.org" --random-password --must-change-password=false "${@:2}" >/dev/null
}
add_token() { # name, scopes
  $GITEA generate-access-token --username "$1" --token-name "setup-$(date +%s%N)" --scopes "$2" --raw
}

# The administrator fills the forge. Its token stays in memory and is never written to disk.
add_user forge-admin --admin
ADMIN_TOKEN=$(add_token forge-admin all)
ADMIN_TOKEN=$ADMIN_TOKEN python3 init/seed.py

# The agent gets its own account, with a token that can only read.
add_user agent-ro
(umask 077; add_token agent-ro read:repository,read:organization > .ro-token)

python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

echo "Ready. Try: .venv/bin/python demo.py"
