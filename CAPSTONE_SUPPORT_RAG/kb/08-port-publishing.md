# Port publishing
By default, container ports are not published to the host. Use docker run -p 8080:80 IMAGE to map host port 8080 to container port 80. The left side is the host port; the right side is the container port. You can bind a published port to a specific host IP, for example 127.0.0.1:8080:80. Publishing changes network exposure and should be intentional. EXPOSE alone does not create a host mapping.
Source: https://docs.docker.com/engine/network/port-publishing/
