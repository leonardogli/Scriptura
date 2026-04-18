#!/bin/bash
echo ""
echo "  ✦ Scriptura — BACKUP Server"
echo "  ──────────────────────────────────────"
echo ""
echo "  Syncing from: ${PRIMARY_HOST:-localhost}:${PRIMARY_PORT:-8080}"
echo "  Serving on:   port ${BACKUP_PORT:-8081}"
echo ""
python3 server_backup.py
