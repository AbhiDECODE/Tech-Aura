#!/usr/bin/env bash
set -euo pipefail

# Verified PostgreSQL restore script for TECH AURA
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file.dump>"
  exit 1
fi

DUMP_FILE="$1"
: "${TARGET_DATABASE_URL:?TARGET_DATABASE_URL must be set}"

if [[ -f "${DUMP_FILE}.sha256" ]]; then
  sha256sum --check "${DUMP_FILE}.sha256"
fi

pg_restore --clean --if-exists --no-owner --no-acl --dbname="${TARGET_DATABASE_URL}" "${DUMP_FILE}"
echo "Restore completed into target database."
