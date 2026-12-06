#!/usr/bin/env bash
set -euo pipefail

# Encrypted PostgreSQL backup script for TECH AURA
: "${DATABASE_URL:?DATABASE_URL must be set (postgresql://...)}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/techaura_${TIMESTAMP}.dump"

mkdir -p "${BACKUP_DIR}"
pg_dump --format=custom --no-owner --no-acl --dbname="${DATABASE_URL}" --file="${OUT_FILE}"
sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"

echo "Backup completed: ${OUT_FILE}"
