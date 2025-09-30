#!/bin/bash

# AutoDemo GCP Deployment Script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ID=${PROJECT_ID:-"your-gcp-project-id"}
REGION=${REGION:-"us-central1"}
SERVICE_NAME="autodemo"
FRONTEND_SERVICE="autodemo-frontend"
BACKEND_SERVICE="autodemo-backend"

echo -e "${GREEN}🚀 Starting AutoDemo deployment to GCP...${NC}"

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}❌ gcloud CLI is not installed. Please install it first.${NC}"
    exit 1
fi

# Check if docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed. Please install it first.${NC}"
    exit 1
fi

# Set project
echo -e "${YELLOW}📋 Setting GCP project to ${PROJECT_ID}...${NC}"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo -e "${YELLOW}🔧 Enabling required GCP APIs...${NC}"
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable storage.googleapis.com

# Configure Docker for GCR
echo -e "${YELLOW}🐳 Configuring Docker for Google Container Registry...${NC}"
gcloud auth configure-docker

# Build and push backend image
echo -e "${YELLOW}🔨 Building backend Docker image...${NC}"
docker build -f Dockerfile.backend -t gcr.io/$PROJECT_ID/autodemo-backend:latest .
docker push gcr.io/$PROJECT_ID/autodemo-backend:latest

# Build and push frontend image
echo -e "${YELLOW}🔨 Building frontend Docker image...${NC}"
docker build -f frontend/Dockerfile -t gcr.io/$PROJECT_ID/autodemo-frontend:latest ./frontend
docker push gcr.io/$PROJECT_ID/autodemo-frontend:latest

# Deploy backend to Cloud Run
echo -e "${YELLOW}🚀 Deploying backend to Cloud Run...${NC}"
gcloud run deploy $BACKEND_SERVICE \
  --image gcr.io/$PROJECT_ID/autodemo-backend:latest \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 3600 \
  --max-instances 10 \
  --set-env-vars "GEMINI_API_KEY=${GEMINI_API_KEY:-your-gemini-api-key}"

# Get backend URL
BACKEND_URL=$(gcloud run services describe $BACKEND_SERVICE --region $REGION --format 'value(status.url)')

# Deploy frontend to Cloud Run
echo -e "${YELLOW}🚀 Deploying frontend to Cloud Run...${NC}"
gcloud run deploy $FRONTEND_SERVICE \
  --image gcr.io/$PROJECT_ID/autodemo-frontend:latest \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 5 \
  --set-env-vars "NEXT_PUBLIC_API_URL=$BACKEND_URL"

# Get frontend URL
FRONTEND_URL=$(gcloud run services describe $FRONTEND_SERVICE --region $REGION --format 'value(status.url)')

echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo -e "${GREEN}🌐 Frontend URL: $FRONTEND_URL${NC}"
echo -e "${GREEN}🔧 Backend URL: $BACKEND_URL${NC}"
echo -e "${YELLOW}💡 Don't forget to set your GEMINI_API_KEY environment variable!${NC}"
