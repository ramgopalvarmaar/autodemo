#!/bin/bash

# AutoDemo GCP Setup Script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🔧 Setting up GCP project for AutoDemo...${NC}"

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}❌ gcloud CLI is not installed. Please install it first.${NC}"
    echo -e "${YELLOW}📥 Install from: https://cloud.google.com/sdk/docs/install${NC}"
    exit 1
fi

# Get project ID
if [ -z "$PROJECT_ID" ]; then
    echo -e "${YELLOW}📋 Please enter your GCP Project ID:${NC}"
    read -p "Project ID: " PROJECT_ID
fi

echo -e "${YELLOW}📋 Setting GCP project to ${PROJECT_ID}...${NC}"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo -e "${YELLOW}🔧 Enabling required GCP APIs...${NC}"
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable storage.googleapis.com
gcloud services enable monitoring.googleapis.com
gcloud services enable logging.googleapis.com

# Create storage buckets
echo -e "${YELLOW}🗄️ Creating storage buckets...${NC}"
gsutil mb -p $PROJECT_ID -c STANDARD -l us-central1 gs://$PROJECT_ID-autodemo-storage || true
gsutil mb -p $PROJECT_ID -c STANDARD -l us-central1 gs://$PROJECT_ID-autodemo-backup || true

# Set up IAM permissions
echo -e "${YELLOW}🔐 Setting up IAM permissions...${NC}"
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')@cloudbuild.gserviceaccount.com" \
    --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')@cloudbuild.gserviceaccount.com" \
    --role="roles/iam.serviceAccountUser"

# Create service account for the application
echo -e "${YELLOW}👤 Creating service account...${NC}"
gcloud iam service-accounts create autodemo-service \
    --display-name="AutoDemo Service Account" \
    --description="Service account for AutoDemo application"

# Grant necessary permissions to service account
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:autodemo-service@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/storage.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:autodemo-service@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

# Create secret for Gemini API key
echo -e "${YELLOW}🔑 Setting up secrets...${NC}"
if [ -z "$GEMINI_API_KEY" ]; then
    echo -e "${YELLOW}📋 Please enter your Gemini API key:${NC}"
    read -p "Gemini API Key: " GEMINI_API_KEY
fi

echo -n "$GEMINI_API_KEY" | gcloud secrets create gemini-api-key --data-file=- || true

# Grant access to the secret
gcloud secrets add-iam-policy-binding gemini-api-key \
    --member="serviceAccount:autodemo-service@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

echo -e "${GREEN}✅ GCP setup completed successfully!${NC}"
echo -e "${GREEN}🎯 Your project is ready for AutoDemo deployment.${NC}"
echo -e "${YELLOW}💡 Next steps:${NC}"
echo -e "${YELLOW}   1. Run: ./scripts/deploy.sh${NC}"
echo -e "${YELLOW}   2. Or use: gcloud builds submit --config cloudbuild.yaml${NC}"
