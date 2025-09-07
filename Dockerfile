# Dockerfile
FROM nixos/nix:latest

ARG WORKDIR=/workspace
ENV WORKDIR=${WORKDIR}

# Enable flakes and configure Nix
RUN echo "experimental-features = nix-command flakes" >> /etc/nix/nix.conf

# Create workspace directory
RUN mkdir -p ${WORKDIR}
WORKDIR ${WORKDIR}

# Install essential packages for testing
RUN nix profile install \
    nixpkgs#python313 \
    nixpkgs#bash \
    nixpkgs#coreutils \
    nixpkgs#curl

# Create a simple health check script
RUN echo '#!/usr/bin/env python3' > /usr/local/bin/health-check && \
    echo 'print("health_check")' >> /usr/local/bin/health-check && \
    chmod +x /usr/local/bin/health-check

# Health check using the installed Python
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=3 \
    CMD python3 -c "print('health_check')"

# Keep container running for testing
CMD ["tail", "-f", "/dev/null"]