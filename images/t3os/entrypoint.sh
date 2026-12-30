#!/bin/sh
# The desktop's entrypoint gives its programs a home of their own. T3 Code and
# the agents keep the one that terminals and SSH have, so a sign-in there counts
# for both, and the T3 Code app finds this server instead of starting another.
# Those sessions take their home from process 1. This program can be started
# with a different one, or without any.
T3_HOME_DIR="$(tr '\0' '\n' </proc/1/environ | sed -n 's/^HOME=//p' | tail -n 1)"
export T3_HOME_DIR="${T3_HOME_DIR:-${HOME:-/root}}"
exec /entrypoint.sh "$@"
