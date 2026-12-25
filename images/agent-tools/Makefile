IMAGE    = ghcr.io/zeishdev/agent-tools
TAG      = latest
PLATFORM = linux/amd64
DIR      = $(shell pwd)
OUT      = $(DIR)/out/$(subst /,-,$(PLATFORM))

.PHONY: build update bundle compose smoke

build:
	docker build -t $(IMAGE):$(TAG) $(DIR)

# Move the lock to each vendor's newest release. TOOLS="claude codex" for some.
update:
	python3 scripts/update_lock.py $(TOOLS)

# The SquashFS that compute mounts, plus the digest a template refers to.
bundle:
	docker buildx build --platform $(PLATFORM) --target bundle --output type=local,dest=$(OUT) $(DIR)
	@cd $(OUT) && shasum -a 256 agent-tools.squashfs

# make compose BASE=ghcr.io/zeishdev/desktop-x11:v1.1.0 AS=<new tag>
# Builds nothing if a CLI doesn't start on top of BASE.
compose:
	docker build --target smoke --output type=cacheonly --build-arg IMAGE=$(BASE) $(DIR)
	docker build --target composed --build-arg IMAGE=$(BASE) -t $(AS) $(DIR)

# make smoke BASE=<a composed image>
smoke:
	docker run --rm --entrypoint bash -v $(DIR)/smoke.sh:/smoke.sh:ro $(BASE) /smoke.sh
