#!/bin/bash
# Start all services

set -e

echo "🚀 Starting Persona Image Generation Service..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Run setup.sh first."
    exit 1
fi

# Start services
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service health
echo "🏥 Checking service health..."

# Check backend
if curl -s http://localhost:8000/api/v1/health > /dev/null; then
    echo "✅ Backend is healthy"
else
    echo "⚠️  Backend is not responding yet"
fi

# Check Airflow
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ Airflow is healthy"
else
    echo "⚠️  Airflow is not responding yet (may take a few minutes)"
fi

# Check Streamlit
if curl -s http://localhost:8501/_stcore/health > /dev/null 2>&1; then
    echo "✅ Frontend is healthy"
else
    echo "⚠️  Frontend is not responding yet"
fi

echo ""
echo "========================================="
echo "Services Started!"
echo "========================================="
echo ""
echo "Access your services at:"
echo "  - Streamlit UI:  http://localhost:8501"
echo "  - API Docs:      http://localhost:8000/docs"
echo "  - Airflow UI:    http://localhost:8080"
echo ""
echo "View logs: docker-compose logs -f"
echo "Stop services: docker-compose down"
echo ""