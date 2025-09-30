#!/bin/bash

# AutoDemo GCP Cleanup Script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PROJECT_ID=${PROJECT_ID:-"your-gcp-project-id"}
REGION=${REGION:-"us-central1"}

echo -e "${RED}⚠️  WARNING: This will delete all AutoDemo resources in project $PROJECT_ID${NC}"
echo -e "${YELLOW}This includes:${NC}"
echo -e "${YELLOW}  - Cloud Run services${NC}"
echo -e "${YELLOW}  - Storage buckets and all data${NC}"
echo -e "${YELLOW}  - Secrets${NC}"
echo -e "${YELLOW}  - Terraform-managed resources (if applicable)${NC}"

read -p "Are you sure you want to continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo -e "${GREEN}✅ Cleanup cancelled${NC}"
    exit 0
fi

echo -e "${YELLOW}🗑️ Starting cleanup...${NC}"

# Delete Cloud Run services
echo -e "${YELLOW}🚀 Deleting Cloud Run services...${NC}"
gcloud run services delete autodemo-backend --region=$REGION --quiet || true
gcloud run services delete autodemo-frontend --region=$REGION --quiet || true

# Delete storage buckets
echo -e "${YELLOW}🗄️ Deleting storage buckets...${NC}"
gsutil rm -r gs://$PROJECT_ID-autodemo-storage || true
gsutil rm -r gs://$PROJECT_ID-autodemo-backup || true

# Delete secrets
echo -e "${YELLOW}🔑 Deleting secrets...${NC}"
gcloud secrets delete gemini-api-key --quiet || true

# Delete service accounts
echo -e "${YELLOW}👤 Deleting service accounts...${NC}"
gcloud iam service-accounts delete autodemo-service@$PROJECT_ID.iam.gserviceaccount.com --quiet || true

# Delete container images
echo -e "${YELLOW}🐳 Deleting container images...${NC}"
gcloud container images delete gcr.io/$PROJECT_ID/autodemo-backend:latest --quiet || true
gcloud container images delete gcr.io/$PROJECT_ID/autodemo-frontend:latest --quiet || true

# Clean up Terraform resources if they exist
if [ -d "terraform" ] && [ -f "terraform/terraform.tfstate" ]; then
    echo -e "${YELLOW}🏗️ Cleaning up Terraform resources...${NC}"
    cd terraform/
    terraform destroy -auto-approve || true
    cd ..
fi

# Disable APIs (optional - uncomment if you want to disable all APIs)
# echo -e "${YELLOW}🔧 Disabling APIs...${NC}"
# gcloud services disable cloudbuild.googleapis.com --force || true
# gcloud services disable run.googleapis.com --force || true
# gcloud services disable containerregistry.googleapis.com --force || true
# gcloud services disable secretmanager.googleapis.com --force || true
# gcloud services disable storage.googleapis.com --force || true

echo -e "${GREEN}✅ Cleanup completed successfully!${NC}"
echo -e "${YELLOW}💡 Note: Some resources may take a few minutes to be fully deleted${NC}"
