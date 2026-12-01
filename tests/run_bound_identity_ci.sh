#!/usr/bin/env bash
# Exercise reviewed observer fixtures only inside a private GitHub runner mount and network.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_OS:-} == Linux ]]
cli=$1
mode=$2
outputs=$3
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
db="$fixture/owners.sqlite"
policy="$fixture/requirements.toml"
hook="$PWD/tests/request_owner_fixture.py"
for event in PreModelRequest PostModelRequest; do
    cat >> "$policy" <<EOF
[[hooks.$event]]
[[hooks.$event.hooks]]
type = "command"
command = "python3 -B '$hook' observe '$db'"
EOF
done
sudo mkdir -p /etc/codex
sudo unshare --net --mount --propagation private bash -eu -c '
    mount -t tmpfs -o mode=0755,size=1m tmpfs /etc/codex
    install -m 0444 "$1" /etc/codex/requirements.toml
    ip link set lo up
    exec runuser -u runner -- python3 -B "$2" "$3" "$4" "$5" --binding "$6"
' -- "$policy" "$PWD/tests/check_same_turn_identity.py" "$cli" "$mode" "$outputs" "$db"
