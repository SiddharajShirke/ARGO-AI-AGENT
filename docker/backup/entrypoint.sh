#!/bin/bash
# ARGO AI Agent Backup Service Entrypoint
# Sets up cron job for automated backups

set -e

echo "Starting ARGO AI Agent Backup Service..."

# Setup cron job
BACKUP_SCHEDULE=${BACKUP_SCHEDULE:-"0 2 * * *"}  # Default: 2 AM daily
echo "${BACKUP_SCHEDULE} /scripts/backup-script.sh >> /tmp/backup.log 2>&1" > /tmp/crontab
crontab /tmp/crontab

echo "Backup schedule set: ${BACKUP_SCHEDULE}"

# Run initial backup
echo "Running initial backup..."
/scripts/backup-script.sh

# Start cron daemon
echo "Starting cron daemon..."
exec crond -f -d 8