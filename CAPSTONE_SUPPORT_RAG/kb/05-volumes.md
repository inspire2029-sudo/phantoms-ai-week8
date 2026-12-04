# Docker volumes
Volumes persist data outside a container's writable layer and are managed by Docker. They are useful for databases and other data that must survive container replacement. Create a named volume with docker volume create NAME and attach it with --mount source=NAME,target=/path. Stopping or removing a container does not remove a separately managed named volume by default. Inspect volumes with docker volume ls and docker volume inspect. A volume is different from a bind mount: Docker manages the volume storage location.
Source: https://docs.docker.com/engine/storage/volumes/
