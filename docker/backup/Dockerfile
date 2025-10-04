# Dockerfile for ARGO AI Agent Backup Service
# Simple backup container for PostgreSQL, Redis, and ChromaDB data

FROM alpine:3.18

# Install required tools
RUN apk add --no-cache \
    postgresql-client \
    redis \
    curl \
    tar \
    gzip \
    bash \
    dcron \
    tzdata

# Create backup user and directories
RUN addgroup -g 1000 backup && \
    adduser -D -u 1000 -G backup backup && \
    mkdir -p /backups /scripts /source && \
    chown -R backup:backup /backups /scripts /source

# Copy backup scripts
COPY backup-script.sh /scripts/backup-script.sh
COPY entrypoint.sh /scripts/entrypoint.sh

# Make scripts executable
RUN chmod +x /scripts/*.sh

# Set working directory
WORKDIR /scripts

# Switch to backup user
USER backup

# Health check
HEALTHCHECK --interval=1m --timeout=10s --retries=3 \
    CMD test -f /backups/last-backup-status || exit 1

# Default command
CMD ["/scripts/entrypoint.sh"]