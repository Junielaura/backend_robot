#!/bin/bash
# Database migration script
# Run from docker-compose directory
set -e

SERVICE=${1:-backend}
ACTION=${2:-upgrade}

if [ "$ACTION" = "init" ]; then
    echo "Initializing migrations..."
    docker compose exec "$SERVICE" flask db init
    docker compose exec "$SERVICE" flask db migrate -m "Initial migration"
    docker compose exec "$SERVICE" flask db upgrade
    echo "Migrations initialized and applied."
elif [ "$ACTION" = "migrate" ]; then
    MSG=${3:-"Auto migration"}
    echo "Creating migration: $MSG"
    docker compose exec "$SERVICE" flask db migrate -m "$MSG"
    docker compose exec "$SERVICE" flask db upgrade
    echo "Migration created and applied."
elif [ "$ACTION" = "upgrade" ]; then
    echo "Upgrading database..."
    docker compose exec "$SERVICE" flask db upgrade
    echo "Database upgraded."
elif [ "$ACTION" = "downgrade" ]; then
    echo "Downgrading database..."
    docker compose exec "$SERVICE" flask db downgrade
    echo "Database downgraded."
elif [ "$ACTION" = "status" ]; then
    docker compose exec "$SERVICE" flask db current
else
    echo "Usage: $0 [service] {init|migrate|upgrade|downgrade|status} [message]"
    exit 1
fi
