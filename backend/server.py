from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import csv
import zipfile
import shutil
import io


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Create directories for file storage
UPLOAD_DIR = Path("/tmp/csv_uploads")
BATCH_DIR = Path("/tmp/csv_batches")
UPLOAD_DIR.mkdir(exist_ok=True)
BATCH_DIR.mkdir(exist_ok=True)

# Store job status in memory (could be moved to DB for production)
job_status = {}

# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class SplitCSVRequest(BaseModel):
    batch_size: int = 30000
    filename: Optional[str] = None

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    total_batches: Optional[int] = None
    message: Optional[str] = None
    zip_ready: bool = False

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "CSV Batch Splitter API"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    # Exclude MongoDB's _id field from the query results
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

def split_csv_file(file_path: Path, batch_size: int, job_id: str, output_dir: Path):
    """Split a CSV file into batches with headers preserved"""
    try:
        job_status[job_id] = {
            "status": "processing",
            "progress": 0,
            "total_batches": 0,
            "message": "Starting to process CSV...",
            "zip_ready": False
        }
        
        with open(file_path, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.reader(csvfile)
            headers = next(reader)  # Get headers
            
            # Count total rows for progress tracking
            total_rows = sum(1 for _ in reader)
            csvfile.seek(0)
            next(reader)  # Skip headers again
            
            total_batches = (total_rows + batch_size - 1) // batch_size
            job_status[job_id]["total_batches"] = total_batches
            
            batch_num = 1
            current_batch = []
            rows_processed = 0
            
            for row in reader:
                current_batch.append(row)
                rows_processed += 1
                
                if len(current_batch) >= batch_size:
                    # Write batch to file
                    batch_filename = output_dir / f"batch_{batch_num}.csv"
                    with open(batch_filename, 'w', newline='', encoding='utf-8') as batch_file:
                        writer = csv.writer(batch_file)
                        writer.writerow(headers)  # Write headers
                        writer.writerows(current_batch)
                    
                    # Update progress
                    progress = int((rows_processed / total_rows) * 100)
                    job_status[job_id]["progress"] = progress
                    job_status[job_id]["message"] = f"Processed batch {batch_num} of {total_batches}"
                    
                    batch_num += 1
                    current_batch = []
            
            # Write remaining rows
            if current_batch:
                batch_filename = output_dir / f"batch_{batch_num}.csv"
                with open(batch_filename, 'w', newline='', encoding='utf-8') as batch_file:
                    writer = csv.writer(batch_file)
                    writer.writerow(headers)
                    writer.writerows(current_batch)
        
        # Create ZIP file
        zip_path = output_dir / "batches.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for batch_file in output_dir.glob("batch_*.csv"):
                zipf.write(batch_file, batch_file.name)
        
        job_status[job_id] = {
            "status": "completed",
            "progress": 100,
            "total_batches": total_batches,
            "message": f"Successfully created {total_batches} batch files",
            "zip_ready": True
        }
        
    except Exception as e:
        job_status[job_id] = {
            "status": "failed",
            "progress": 0,
            "total_batches": 0,
            "message": f"Error: {str(e)}",
            "zip_ready": False
        }

@api_router.post("/upload-csv")
async def upload_csv(background_tasks: BackgroundTasks, file: UploadFile = File(...), batch_size: int = 30000):
    """Upload a CSV file and split it into batches"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    # Save uploaded file
    file_path = UPLOAD_DIR / f"{job_id}_{file.filename}"
    with open(file_path, 'wb') as f:
        content = await file.read()
        f.write(content)
    
    # Create job directory
    job_dir = BATCH_DIR / job_id
    job_dir.mkdir(exist_ok=True)
    
    # Start background processing
    background_tasks.add_task(split_csv_file, file_path, batch_size, job_id, job_dir)
    
    return {"job_id": job_id, "message": "CSV upload successful, processing started"}

@api_router.get("/job-status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get the status of a CSV splitting job"""
    if job_id not in job_status:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobStatusResponse(job_id=job_id, **job_status[job_id])

@api_router.get("/download-batches/{job_id}")
async def download_batches(job_id: str):
    """Download the ZIP file containing all batches"""
    if job_id not in job_status:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if not job_status[job_id].get("zip_ready", False):
        raise HTTPException(status_code=400, detail="Batches are not ready yet")
    
    zip_path = BATCH_DIR / job_id / "batches.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="ZIP file not found")
    
    return FileResponse(
        path=zip_path,
        filename=f"csv_batches_{job_id}.zip",
        media_type="application/zip"
    )

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()