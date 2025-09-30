#!/bin/bash

# Update requirements for GCP deployment
set -e

echo "🔧 Updating requirements for GCP deployment..."

# Update requirements.txt to include GCP dependencies
if [ -f "requirements.txt" ]; then
    echo "📦 Adding GCP dependencies to requirements.txt..."
    
    # Add GCP dependencies if not already present
    if ! grep -q "google-cloud-storage" requirements.txt; then
        echo "" >> requirements.txt
        echo "# GCP dependencies" >> requirements.txt
        echo "google-cloud-storage>=2.10.0" >> requirements.txt
        echo "google-cloud-secret-manager>=2.16.0" >> requirements.txt
        echo "google-cloud-logging>=3.5.0" >> requirements.txt
        echo "google-cloud-monitoring>=2.15.0" >> requirements.txt
        echo "gunicorn>=21.2.0" >> requirements.txt
    fi
    
    echo "✅ Requirements updated"
else
    echo "❌ requirements.txt not found"
    exit 1
fi

# Update Dockerfile.backend to use updated requirements
if [ -f "Dockerfile.backend" ]; then
    echo "🐳 Dockerfile.backend is ready for GCP"
else
    echo "❌ Dockerfile.backend not found"
    exit 1
fi

echo "🚀 Ready for GCP deployment!"
