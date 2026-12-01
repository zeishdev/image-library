IMAGE = ghcr.io/zeishdev/docker
TAG   = latest

.PHONY: build smoke

build:
	docker build -t $(IMAGE):$(TAG) .

# Runs dockerd inside a privileged container and checks hello-world and a
# two-service compose stack. This exercises the entrypoint, not the microVM.
smoke: build
	./smoke.sh $(IMAGE):$(TAG)
