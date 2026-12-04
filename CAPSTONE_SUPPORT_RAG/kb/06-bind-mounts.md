# Bind mounts
A bind mount makes an existing file or directory on the Docker daemon host available at a path inside a container. Use --mount type=bind,src=/host/path,dst=/container/path. Bind mounts are useful for sharing source code and configuration during development. They are tied to the host filesystem layout and are writable by default; use readonly or ro when container writes are not needed. With a remote Docker daemon, the source path is resolved on the daemon host, not the CLI client.
Source: https://docs.docker.com/engine/storage/bind-mounts/
