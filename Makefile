.PHONY: build agent-tools base desktop-x11 docker t3os ubuntu volume-server workstation

build: base desktop-x11 docker t3os ubuntu volume-server workstation

base:
	$(MAKE) -C images/base build

desktop-x11: base
	$(MAKE) -C images/desktop-x11 build

agent-tools:
	$(MAKE) -C images/agent-tools build

docker:
	$(MAKE) -C images/docker build

t3os:
	$(MAKE) -C images/t3os build

ubuntu:
	$(MAKE) -C images/ubuntu build

volume-server:
	$(MAKE) -C images/volume-server build

workstation: base
	$(MAKE) -C images/workstation build
