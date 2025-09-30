#!/usr/bin/env python3
"""
Update server configuration for GCP deployment
"""
import os
import sys
from pathlib import Path

def update_server_for_gcp():
    """Update server configuration for GCP deployment"""
    
    # Read the current server file
    server_file = Path("server/main.py")
    if not server_file.exists():
        print("❌ Server file not found")
        return False
    
    content = server_file.read_text()
    
    # Add GCP storage configuration
    gcp_imports = """
# GCP imports
try:
    from google.cloud import storage
    from google.cloud import secretmanager
    GCP_AVAILABLE = True
except ImportError:
    GCP_AVAILABLE = False
    print("GCP libraries not available, using local storage")
"""
    
    # Add GCP storage functions
    gcp_functions = """
def get_gcp_storage_client():
    \"\"\"Get GCP storage client\"\"\"
    if not GCP_AVAILABLE:
        return None
    return storage.Client()

def get_secret(secret_name: str) -> str:
    \"\"\"Get secret from Secret Manager\"\"\"
    if not GCP_AVAILABLE:
        return os.environ.get(secret_name, "")
    
    try:
        client = secretmanager.SecretManagerServiceClient()
        project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
        if not project_id:
            return os.environ.get(secret_name, "")
        
        name = f"projects/{project_id}/secrets/{secret_name}/versions/latest"
        response = client.access_secret_version(request={"name": name})
        return response.payload.data.decode("UTF-8")
    except Exception as e:
        print(f"Error getting secret {secret_name}: {e}")
        return os.environ.get(secret_name, "")

def upload_to_gcp_storage(file_path: Path, bucket_name: str, blob_name: str) -> str:
    \"\"\"Upload file to GCP storage\"\"\"
    if not GCP_AVAILABLE:
        return str(file_path)
    
    try:
        client = get_gcp_storage_client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)
        blob.upload_from_filename(str(file_path))
        return f"gs://{bucket_name}/{blob_name}"
    except Exception as e:
        print(f"Error uploading to GCP storage: {e}")
        return str(file_path)
"""
    
    # Update the imports section
    if "from google.cloud import storage" not in content:
        # Find the import section and add GCP imports
        import_end = content.find("from autodemo.analyze import")
        if import_end != -1:
            content = content[:import_end] + gcp_imports + "\n" + content[import_end:]
    
    # Add GCP functions before the app definition
    if "def get_gcp_storage_client():" not in content:
        app_start = content.find("app = FastAPI(title=\"AutoDemo Web\")")
        if app_start != -1:
            content = content[:app_start] + gcp_functions + "\n" + content[app_start:]
    
    # Update the WORK_DIR to use GCP storage if available
    work_dir_section = """
# Use GCP storage if available, otherwise local storage
if GCP_AVAILABLE and os.environ.get("GOOGLE_CLOUD_PROJECT"):
    # Use GCP storage for job files
    STORAGE_BUCKET = os.environ.get("STORAGE_BUCKET", f"{os.environ.get('GOOGLE_CLOUD_PROJECT')}-autodemo-storage")
    WORK_DIR = Path("/tmp/jobs")  # Temporary local storage
    USE_GCP_STORAGE = True
else:
    WORK_DIR = BASE_DIR / "jobs"
    USE_GCP_STORAGE = False
"""
    
    if "USE_GCP_STORAGE" not in content:
        # Replace the existing WORK_DIR definition
        old_work_dir = "WORK_DIR = BASE_DIR / \"jobs\""
        if old_work_dir in content:
            content = content.replace(old_work_dir, work_dir_section.strip())
    
    # Write the updated content
    server_file.write_text(content)
    print("✅ Server configuration updated for GCP")
    return True

if __name__ == "__main__":
    success = update_server_for_gcp()
    if success:
        print("🚀 Server is ready for GCP deployment")
    else:
        print("❌ Failed to update server configuration")
        sys.exit(1)
