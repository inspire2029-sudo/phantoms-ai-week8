# Build context and COPY
The build context is the set of files the builder can access during a build. The final argument to docker build identifies the context, commonly the current directory (.). COPY reads files from this context and places them in the image filesystem. Files excluded by .dockerignore are not sent as part of the context. Keep the context small: exclude version-control metadata, caches, local virtual environments, and secrets. Do not assume COPY can read arbitrary host paths outside the context.
Source: https://docs.docker.com/build/concepts/context/
