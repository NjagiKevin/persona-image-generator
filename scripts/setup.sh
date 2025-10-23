#!/bin/bash
# Setup script for Persona Image Generation Service

set -e

echo "========================================="
echo "Persona Image Generation - Setup"
echo "========================================="

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. Please review and update as needed."
else
    echo "✅ .env file already exists"
fi

# Create storage directories
echo "📁 Creating storage directories..."
mkdir -p storage/uploads
mkdir -p storage/outputs
mkdir -p storage/models
mkdir -p storage/temp
echo "✅ Storage directories created"

# Set proper permissions
echo "🔐 Setting permissions..."
chmod -R 755 storage
echo "✅ Permissions set"

# Pull and build images
echo "🐳 Building Docker images..."
docker-compose build

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Review and update .env file if needed"
echo "2. Start services: docker-compose up -d"
echo "3. Initialize Airflow: docker-compose up airflow-init"
echo "4. Access services:"
echo "   - Streamlit UI: http://localhost:8501"
echo "   - FastAPI Docs: http://localhost:8000/docs"
echo "   - Airflow UI: http://localhost:8080 (admin/admin)"
echo ""