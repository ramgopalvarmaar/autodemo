# AutoDemo Project Structure

This document outlines the restructured project for Google Cloud Platform deployment.

## 📁 Directory Structure

```
demo-ai/
├── autodemo/                    # Core Python module
│   ├── __init__.py
│   ├── __main__.py
│   ├── analyze.py              # Video analysis with Gemini
│   ├── cli.py                  # Command-line interface
│   ├── compose.py              # Video composition
│   ├── config.py               # Configuration management
│   ├── flow.py                 # YAML flow processing
│   ├── gemini_image.py         # Gemini image analysis
│   ├── gemini.py               # Gemini API integration
│   ├── narrate.py              # Narration generation
│   ├── record.py               # Browser recording
│   ├── screenrecord.py         # Screen recording
│   ├── text_utils.py           # Text processing utilities
│   └── voiceover.py            # Voice synthesis
├── frontend/                   # Next.js web application
│   ├── app/                    # Next.js 13+ app directory
│   ├── components/             # React components
│   ├── lib/                    # Utility functions
│   ├── public/                 # Static assets
│   ├── Dockerfile              # Frontend container
│   ├── next.config.js          # Next.js configuration
│   ├── package.json            # Node.js dependencies
│   └── tailwind.config.js      # Tailwind CSS config
├── server/                     # FastAPI backend
│   └── main.py                 # Main API server
├── terraform/                  # Infrastructure as Code
│   ├── main.tf                 # Main Terraform configuration
│   ├── variables.tf            # Variable definitions
│   └── terraform.tfvars.example # Example variables
├── scripts/                    # Deployment and utility scripts
│   ├── deploy.sh              # Main deployment script
│   ├── setup-gcp.sh           # GCP project setup
│   ├── monitor.sh              # Monitoring and health checks
│   ├── cleanup.sh             # Resource cleanup
│   ├── update-server.py       # Server configuration updates
│   └── update-requirements.sh # Requirements management
├── jobs/                       # Local job storage (development)
├── voices/                     # Voice preview files
├── Dockerfile.backend          # Backend container
├── docker-compose.yml          # Local development
├── cloudbuild.yaml            # Cloud Build configuration
├── app.yaml                   # App Engine configuration
├── requirements.txt           # Python dependencies
├── requirements-gcp.txt        # GCP-specific dependencies
├── env.example                # Environment variables template
├── .gcloudignore              # GCP deployment ignore file
├── cloud-storage.yaml         # Storage configuration
├── GCP_DEPLOYMENT.md          # Deployment guide
└── PROJECT_STRUCTURE.md      # This file
```

## 🏗️ Architecture Components

### Backend (Python/FastAPI)
- **Location**: `server/main.py`
- **Container**: `Dockerfile.backend`
- **Dependencies**: `requirements.txt`
- **Features**:
  - Video upload and processing
  - Gemini AI integration
  - Voice synthesis
  - Video composition
  - Job management

### Frontend (Next.js/React)
- **Location**: `frontend/`
- **Container**: `frontend/Dockerfile`
- **Dependencies**: `frontend/package.json`
- **Features**:
  - Modern web interface
  - Video upload
  - Job status tracking
  - Waveform visualization
  - Responsive design

### Infrastructure (Terraform)
- **Location**: `terraform/`
- **Configuration**: `main.tf`, `variables.tf`
- **Features**:
  - Cloud Run services
  - Cloud Storage buckets
  - Secret Manager
  - IAM roles and permissions

## 🚀 Deployment Options

### 1. Cloud Run (Recommended)
- **Configuration**: `cloudbuild.yaml`
- **Scripts**: `scripts/deploy.sh`
- **Features**: Auto-scaling, serverless, cost-effective

### 2. App Engine
- **Configuration**: `app.yaml`
- **Features**: Managed platform, easy deployment

### 3. Terraform (Production)
- **Configuration**: `terraform/`
- **Features**: Infrastructure as Code, reproducible deployments

## 🔧 Development vs Production

### Development
- Uses local storage (`jobs/` directory)
- Docker Compose for local testing
- Environment variables from `.env`

### Production
- Uses Cloud Storage for file persistence
- Cloud Run for serverless deployment
- Secret Manager for API keys
- Cloud Logging and Monitoring

## 📦 Container Strategy

### Backend Container
- **Base**: Python 3.11-slim
- **Dependencies**: FFmpeg, Python packages
- **Features**: Video processing, AI integration
- **Resources**: 2 CPU, 2GB RAM

### Frontend Container
- **Base**: Node.js 18-alpine
- **Build**: Multi-stage build for optimization
- **Features**: Static site generation
- **Resources**: 1 CPU, 512MB RAM

## 🔒 Security Considerations

### Secrets Management
- API keys stored in Secret Manager
- Environment variables for configuration
- IAM roles for service accounts

### Network Security
- HTTPS only in production
- CORS configuration for frontend
- Private networking options available

### Data Protection
- Encryption at rest for storage
- Secure file uploads
- Automatic cleanup of temporary files

## 📊 Monitoring and Logging

### Cloud Logging
- Application logs
- Error tracking
- Performance metrics

### Cloud Monitoring
- Service health
- Resource usage
- Custom metrics

### Health Checks
- Service availability
- API endpoint testing
- Resource status monitoring

## 💰 Cost Optimization

### Auto-scaling
- Services scale to zero when idle
- Configurable min/max instances
- Resource limits per service

### Storage Lifecycle
- Automatic file cleanup
- Storage class transitions
- Cost-effective storage tiers

### Resource Management
- CPU and memory limits
- Timeout configurations
- Instance type optimization

## 🔄 CI/CD Pipeline

### Cloud Build
- Automated builds on code changes
- Multi-stage Docker builds
- Automated deployments

### Git Integration
- Repository triggers
- Branch-based deployments
- Rollback capabilities

## 📈 Scaling Strategy

### Horizontal Scaling
- Cloud Run auto-scaling
- Load balancing
- Multi-region deployment

### Vertical Scaling
- Resource allocation
- Performance optimization
- Cost management

## 🗂️ File Organization

### Core Application
- `autodemo/`: Core Python module
- `server/`: FastAPI backend
- `frontend/`: Next.js frontend

### Infrastructure
- `terraform/`: Infrastructure as Code
- `scripts/`: Deployment automation
- Configuration files for different platforms

### Documentation
- `GCP_DEPLOYMENT.md`: Deployment guide
- `PROJECT_STRUCTURE.md`: This file
- `README.md`: Main project documentation

## 🚨 Troubleshooting

### Common Issues
1. **Build Failures**: Check Dockerfile and dependencies
2. **Deployment Errors**: Verify IAM permissions
3. **Service Issues**: Check logs and resource limits
4. **Storage Problems**: Verify bucket permissions

### Debug Tools
- `scripts/monitor.sh`: Health checks
- `scripts/cleanup.sh`: Resource cleanup
- Cloud Console: GCP management interface

---

This structure provides a scalable, maintainable, and production-ready deployment for AutoDemo on Google Cloud Platform.
