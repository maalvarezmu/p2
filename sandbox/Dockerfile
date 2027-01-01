# Minimal image to run untrusted submissions: Python + C++ toolchain, nothing else.
FROM debian:12-slim

# Install only the runtimes we support. No network tools, no extras.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        g++ \
    && rm -rf /var/lib/apt/lists/*

# A non-root user to run untrusted code (defense in depth).
RUN useradd --create-home --uid 1000 runner

# Working directory where the mounted submission code will live.
WORKDIR /work

USER runner
