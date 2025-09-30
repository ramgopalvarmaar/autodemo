#!/bin/bash

# AutoDemo GCP Monitoring Script
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PROJECT_ID=${PROJECT_ID:-"your-gcp-project-id"}
REGION=${REGION:-"us-central1"}

echo -e "${GREEN}📊 AutoDemo GCP Monitoring Dashboard${NC}"

# Check Cloud Run services
echo -e "${YELLOW}🔍 Checking Cloud Run services...${NC}"
gcloud run services list --region=$REGION --project=$PROJECT_ID

# Check storage buckets
echo -e "${YELLOW}🗄️ Checking storage buckets...${NC}"
gsutil ls -p $PROJECT_ID

# Check recent logs
echo -e "${YELLOW}📝 Recent logs (last 10 minutes)...${NC}"
gcloud logging read "resource.type=cloud_run_revision" \
  --project=$PROJECT_ID \
  --limit=20 \
  --format="table(timestamp,severity,textPayload)" \
  --freshness=10m

# Check service health
echo -e "${YELLOW}🏥 Service health check...${NC}"
BACKEND_URL=$(gcloud run services describe autodemo-backend --region=$REGION --project=$PROJECT_ID --format='value(status.url)')
FRONTEND_URL=$(gcloud run services describe autodemo-frontend --region=$REGION --project=$PROJECT_ID --format='value(status.url)')

echo -e "${GREEN}🌐 Backend URL: $BACKEND_URL${NC}"
echo -e "${GREEN}🌐 Frontend URL: $FRONTEND_URL${NC}"

# Test endpoints
echo -e "${YELLOW}🧪 Testing endpoints...${NC}"
if curl -s -f "$BACKEND_URL/api/status" > /dev/null; then
    echo -e "${GREEN}✅ Backend API is healthy${NC}"
else
    echo -e "${RED}❌ Backend API is not responding${NC}"
fi

if curl -s -f "$FRONTEND_URL" > /dev/null; then
    echo -e "${GREEN}✅ Frontend is healthy${NC}"
else
    echo -e "${RED}❌ Frontend is not responding${NC}"
fi

# Check resource usage
echo -e "${YELLOW}📈 Resource usage...${NC}"
gcloud monitoring metrics list --filter="resource.type=cloud_run_revision" --project=$PROJECT_ID --limit=5

echo -e "${GREEN}✅ Monitoring complete!${NC}"
