.PHONY: build agent-tools base desktop-x11 docker ubuntu workstation

build: base desktop-x11 docker ubuntu workstation

base:
	$(MAKE) -C images/base build

desktop-x11: base
	$(MAKE) -C images/desktop-x11 build

agent-tools:
	$(MAKE) -C images/agent-tools build

docker:
	$(MAKE) -C images/docker build

ubuntu:
	$(MAKE) -C images/ubuntu build

workstation: base
	$(MAKE) -C images/workstation build
