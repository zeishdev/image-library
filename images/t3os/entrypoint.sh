#!/bin/sh
# The desktop's entrypoint gives its programs a home of their own. T3 Code and
# the agents keep the one that terminals and SSH have, so a sign-in there counts
# for both.
export T3_HOME_DIR="${HOME:-/root}"
exec /entrypoint.sh "$@"
