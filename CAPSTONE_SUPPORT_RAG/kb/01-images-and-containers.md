# Docker images and containers
An image is a read-only template used to create containers. A container is a runnable instance of an image with its own process space, filesystem view, and configuration. Multiple containers can be created from the same image. Building an image does not start a container. Running a container creates and starts one from an image. Removing a container does not automatically remove the image.
Useful commands: docker image ls, docker pull IMAGE, docker run IMAGE, docker ps, docker ps -a, docker stop NAME, docker rm NAME.
Source: https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-an-image/
