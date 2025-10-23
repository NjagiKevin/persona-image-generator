#!/bin/bash
# View service logs

SERVICE=${1:-all}

if [ "$SERVICE" = "all" ]; then
    echo "📋 Showing logs for all services..."
    docker-compose logs -f
elif [ "$SERVICE" = "backend" ]; then
    echo "📋 Showing backend logs..."
    docker-compose logs -f backend
elif [ "$SERVICE" = "frontend" ]; then
    echo "📋 Showing frontend logs..."
    docker-compose logs -f frontend
elif [ "$SERVICE" = "airflow" ]; then
    echo "📋 Showing Airflow logs..."
    docker-compose logs -f airflow-scheduler airflow-worker
else
    echo "Usage: ./scripts/logs.sh [all|backend|frontend|airflow]"
    exit 1
fi