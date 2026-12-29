#!/bin/sh
set -eu

# Keep T3 and the agents on the same credential paths as the Zeish terminal.
export T3OS_AGENT_HOME="${HOME:-/root}"
exec /entrypoint.sh "$@"
