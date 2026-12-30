# nvm (Node), pyenv (Python), g (Go) — available in login and `docker exec` shells.
export NVM_DIR="/home/user/.nvm"
# nvm needs about 0.2 s of every shell's start to work out which version to use. Keep the
# one that is on PATH already, or follow the files of the default alias to an installed
# one. nvm still does it itself if neither leads anywhere.
if [ -s "$NVM_DIR/nvm.sh" ]; then
	case ":$PATH:" in
	*":${NVM_BIN:-none}:"*) node_bin="$NVM_BIN" ;;
	*)
		node_version=default
		for _ in 1 2 3 4 5; do
			[ -f "$NVM_DIR/alias/$node_version" ] || break
			read -r node_version <"$NVM_DIR/alias/$node_version"
		done
		node_bin="$NVM_DIR/versions/node/$node_version/bin"
		;;
	esac
	if [ -x "$node_bin/node" ]; then
		case ":$PATH:" in *":$node_bin:"*) ;; *) export PATH="$node_bin:$PATH" ;; esac
		export NVM_BIN="$node_bin" NVM_INC="${node_bin%/bin}/include/node"
		\. "$NVM_DIR/nvm.sh" --no-use
	else
		\. "$NVM_DIR/nvm.sh"
	fi
	unset -v node_bin node_version
fi

export PYENV_ROOT="/home/user/.pyenv"
export GOROOT="/home/user/.go"
export GOPATH="/home/user/go"
export PATH="$PYENV_ROOT/bin:$PYENV_ROOT/shims:$GOROOT/bin:$GOPATH/bin:/home/user/.local/bin:$PATH"
# Last, so a CLI installed with npm (nvm put its bin directory on PATH above) wins.
export PATH="$PATH:/opt/zeish/agent-tools/bin"

command -v pyenv >/dev/null 2>&1 && eval "$(pyenv init -)"
