# AutoDemo GCP Deployment Guide

This guide will help you deploy AutoDemo to Google Cloud Platform using Cloud Run, Cloud Storage, and other GCP services.

## 🏗️ Architecture Overview

The GCP deployment consists of:

- **Frontend**: Next.js app deployed to Cloud Run
- **Backend**: FastAPI server deployed to Cloud Run  
- **Storage**: Cloud Storage buckets for video files and assets
- **Secrets**: Secret Manager for API keys
- **Monitoring**: Cloud Logging and Monitoring

## 📋 Prerequisites

1. **Google Cloud SDK**: Install and configure `gcloud` CLI
2. **Docker**: For building container images
3. **GCP Project**: Create a new GCP project or use existing one
4. **Billing**: Enable billing on your GCP project
5. **API Keys**: Get your Gemini API key from Google AI Studio

## 🚀 Quick Start

### 1. Initial Setup

```bash
# Clone and navigate to the project
cd /path/to/autodemo

# Set your GCP project ID
export PROJECT_ID="your-gcp-project-id"
export GEMINI_API_KEY="your-gemini-api-key"

# Run the setup script
./scripts/setup-gcp.sh
```

### 2. Deploy to GCP

```bash
# Deploy using the automated script
./scripts/deploy.sh

# Or deploy using Cloud Build
gcloud builds submit --config cloudbuild.yaml
```

### 3. Verify Deployment

```bash
# Check service status
./scripts/monitor.sh

# Get service URLs
gcloud run services list --region=us-central1
```

## 🔧 Manual Setup (Alternative)

### 1. Enable Required APIs

```bash
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable storage.googleapis.com
```

### 2. Create Storage Buckets

```bash
# Main storage bucket
gsutil mb -p $PROJECT_ID -c STANDARD -l us-central1 gs://$PROJECT_ID-autodemo-storage

# Backup bucket
gsutil mb -p $PROJECT_ID -c STANDARD -l us-central1 gs://$PROJECT_ID-autodemo-backup
```

### 3. Store Secrets

```bash
# Store Gemini API key
echo -n "$GEMINI_API_KEY" | gcloud secrets create gemini-api-key --data-file=-
```

### 4. Build and Deploy

```bash
# Build backend image
docker build -f Dockerfile.backend -t gcr.io/$PROJECT_ID/autodemo-backend:latest .
docker push gcr.io/$PROJECT_ID/autodemo-backend:latest

# Build frontend image
docker build -f frontend/Dockerfile -t gcr.io/$PROJECT_ID/autodemo-frontend:latest ./frontend
docker push gcr.io/$PROJECT_ID/autodemo-frontend:latest

# Deploy backend
gcloud run deploy autodemo-backend \
  --image gcr.io/$PROJECT_ID/autodemo-backend:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 3600 \
  --max-instances 10

# Deploy frontend
gcloud run deploy autodemo-frontend \
  --image gcr.io/$PROJECT_ID/autodemo-frontend:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 5
```

## 🏗️ Infrastructure as Code (Terraform)

For production deployments, use Terraform to manage infrastructure:

```bash
cd terraform/

# Initialize Terraform
terraform init

# Create terraform.tfvars file
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your values

# Plan deployment
terraform plan

# Apply infrastructure
terraform apply
```

## 📊 Monitoring and Logs

### View Logs

```bash
# Backend logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=autodemo-backend" --limit=50

# Frontend logs  
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=autodemo-frontend" --limit=50
```

### Monitor Performance

```bash
# Check service metrics
gcloud monitoring metrics list --filter="resource.type=cloud_run_revision"

# View service health
./scripts/monitor.sh
```

## 🔒 Security Best Practices

1. **Secrets Management**: Use Secret Manager for API keys
2. **IAM Roles**: Follow principle of least privilege
3. **Network Security**: Use VPC if needed for private communication
4. **Data Encryption**: Enable encryption at rest for storage buckets
5. **Access Control**: Use IAM to control access to resources

## 💰 Cost Optimization

1. **Auto-scaling**: Services scale to zero when not in use
2. **Storage Lifecycle**: Configure lifecycle rules for old files
3. **Resource Limits**: Set appropriate CPU/memory limits
4. **Monitoring**: Use Cloud Monitoring to track costs

## 🚨 Troubleshooting

### Common Issues

1. **Build Failures**: Check Dockerfile and dependencies
2. **Deployment Errors**: Verify IAM permissions
3. **Service Unavailable**: Check logs and resource limits
4. **Storage Issues**: Verify bucket permissions and lifecycle rules

### Debug Commands

```bash
# Check service status
gcloud run services describe autodemo-backend --region=us-central1

# View recent errors
gcloud logging read "severity>=ERROR" --limit=20

# Test endpoints
curl -f https://your-backend-url/api/status
```

## 🔄 CI/CD Pipeline

Set up automated deployments using Cloud Build:

1. Connect your repository to Cloud Build
2. Configure triggers for main branch
3. Use `cloudbuild.yaml` for build configuration
4. Set up notifications for deployment status

## 📈 Scaling

### Horizontal Scaling

- Cloud Run automatically scales based on traffic
- Configure max instances based on expected load
- Use load balancing for multiple regions

### Vertical Scaling

- Adjust CPU and memory limits in Cloud Run
- Monitor resource usage and optimize accordingly
- Consider using different instance types for different workloads

## 🗑️ Cleanup

To remove all resources:

```bash
# Delete Cloud Run services
gcloud run services delete autodemo-backend --region=us-central1
gcloud run services delete autodemo-frontend --region=us-central1

# Delete storage buckets
gsutil rm -r gs://$PROJECT_ID-autodemo-storage
gsutil rm -r gs://$PROJECT_ID-autodemo-backup

# Delete secrets
gcloud secrets delete gemini-api-key

# If using Terraform
cd terraform/
terraform destroy
```

## 📞 Support

For issues and questions:

1. Check the logs using `./scripts/monitor.sh`
2. Review GCP documentation for Cloud Run and Storage
3. Check the AutoDemo GitHub repository for updates
4. Open an issue in the project repository

---

**Happy Deploying! 🚀**
