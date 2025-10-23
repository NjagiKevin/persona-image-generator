#!/bin/bash
# Clean up temporary files and old outputs

set -e

echo "🧹 Cleaning up temporary files..."

# Clean temp directory
if [ -d "storage/temp" ]; then
    echo "Removing temp files..."
    rm -rf storage/temp/*
    echo "✅ Temp files removed"
fi

# Optionally clean old outputs (uncomment if needed)
# echo "Removing old outputs..."
# find storage/outputs -type f -mtime +7 -delete
# echo "✅ Old outputs removed"

# Clean old uploads (uncomment if needed)
# echo "Removing old uploads..."
# find storage/uploads -type f -mtime +1 -delete
# echo "✅ Old uploads removed"

# Clean Docker resources
read -p "Clean Docker resources (images, volumes)? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Cleaning Docker resources..."
    docker-compose down -v
    docker system prune -f
    echo "✅ Docker resources cleaned"
fi

echo ""
echo "✅ Cleanup complete!"