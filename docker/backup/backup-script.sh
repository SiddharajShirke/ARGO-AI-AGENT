#!/bin/bash
# ARGO AI Agent Backup Script
# Performs automated backups of PostgreSQL, Redis, and ChromaDB data

set -e

# Configuration
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-30}

# Database configuration from environment
POSTGRES_HOST=${POSTGRES_HOST:-postgres}
POSTGRES_USER=${POSTGRES_USER:-argo_user}
POSTGRES_DB=${POSTGRES_DB:-indian_ocean_argo}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-argo_password}

# Create backup directories
mkdir -p "${BACKUP_DIR}/postgres/${DATE}"
mkdir -p "${BACKUP_DIR}/redis/${DATE}"
mkdir -p "${BACKUP_DIR}/chromadb/${DATE}"

echo "Starting backup process at $(date)"

# PostgreSQL Backup
echo "Backing up PostgreSQL database..."
export PGPASSWORD="${POSTGRES_PASSWORD}"
if pg_dump -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -f "${BACKUP_DIR}/postgres/${DATE}/postgres_backup.sql"; then
    echo "PostgreSQL backup completed successfully"
    gzip "${BACKUP_DIR}/postgres/${DATE}/postgres_backup.sql"
else
    echo "PostgreSQL backup failed"
    exit 1
fi

# Redis Backup
echo "Backing up Redis data..."
if [ -d "/source/redis" ]; then
    if cp -r /source/redis/* "${BACKUP_DIR}/redis/${DATE}/"; then
        echo "Redis backup completed successfully"
        tar -czf "${BACKUP_DIR}/redis/${DATE}/redis_backup.tar.gz" -C "${BACKUP_DIR}/redis/${DATE}" .
        rm -rf "${BACKUP_DIR}/redis/${DATE}/"*.rdb "${BACKUP_DIR}/redis/${DATE}/"*.aof 2>/dev/null || true
    else
        echo "Redis backup failed"
    fi
else
    echo "Redis source directory not found, skipping..."
fi

# ChromaDB Backup
echo "Backing up ChromaDB data..."
if [ -d "/source/chromadb" ]; then
    if cp -r /source/chromadb/* "${BACKUP_DIR}/chromadb/${DATE}/"; then
        echo "ChromaDB backup completed successfully"
        tar -czf "${BACKUP_DIR}/chromadb/${DATE}/chromadb_backup.tar.gz" -C "${BACKUP_DIR}/chromadb/${DATE}" .
        rm -rf "${BACKUP_DIR}/chromadb/${DATE}/"!(*.tar.gz) 2>/dev/null || true
    else
        echo "ChromaDB backup failed"
    fi
else
    echo "ChromaDB source directory not found, skipping..."
fi

# Cleanup old backups
echo "Cleaning up old backups..."
find "${BACKUP_DIR}" -type d -name "20*" -mtime +${RETENTION_DAYS} -exec rm -rf {} + 2>/dev/null || true

# Create backup status file
echo "success:$(date)" > /backups/last-backup-status

echo "Backup process completed at $(date)"