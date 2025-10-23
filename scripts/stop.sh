#!/bin/bash
# Stop all services

echo "🛑 Stopping Persona Image Generation Service..."

docker-compose down

echo "✅ All services stopped"
echo ""
echo "To start again: ./scripts/start.sh"
echo "To remove all data: docker-compose down -v"