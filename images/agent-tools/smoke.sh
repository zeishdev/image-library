#!/bin/bash
# Run inside an image that has the tools at /opt/zeish/agent-tools: every CLI
# must resolve from the bundle, run as the unprivileged user, and report the
# version in its lock file.
set -uo pipefail
root=/opt/zeish/agent-tools
export HOME=/home/user USER=user
failed=0
for entry in agy:antigravity claude:claude codex:codex grok:grok opencode:opencode; do
	command=${entry%%:*}
	tool=${entry##*:}
	want=$(jq -r .version "$root/lock/$tool.json")
	path=$(runuser -u user -- bash -lc "command -v $command")
	got=$(cd /tmp && runuser -u user -- bash -lc "$command --version" 2>&1)
	if [ "$path" = "$root/bin/$command" ] && grep -qF -- "$want" <<<"$got"; then
		echo "ok   $command $want"
	else
		echo "FAIL $command: want $want from $root/bin, got '${got:0:200}' from '$path'"
		failed=1
	fi
done
exit "$failed"
