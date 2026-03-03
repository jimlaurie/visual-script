from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks
from pydantic import BaseModel
import uuid
from datetime import datetime
from pathlib import Path
import logging
import asyncio

from app.services.sketch_to_3d import convert_sketch_to_3d

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory store for now (will migrate to database later)
projects_store = {}

# Upload directory
UPLOADS_DIR = Path(__file__).parent.parent.parent / "projects" / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

MODELS_DIR = Path(__file__).parent.parent.parent / "projects" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

class ProjectCreate(BaseModel):
    title: str
    synopsis: str
    genres: list[str]
    tone: str

class ProjectResponse(BaseModel):
    id: str
    title: str
    synopsis: str
    genres: list[str]
    tone: str
    created_at: str
    sketch_path: str | None = None
    model_path: str | None = None
    model_status: str = "pending"

class SketchUploadResponse(BaseModel):
    project_id: str
    sketch_path: str
    file_size: int

class Model3DResponse(BaseModel):
    project_id: str
    model_path: str | None
    status: str
    task_id: str | None = None

@router.post("", response_model=ProjectResponse)
async def create_project(project: ProjectCreate):
    """Create a new project"""
    project_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    
    project_data = {
        "id": project_id,
        "title": project.title,
        "synopsis": project.synopsis,
        "genres": project.genres,
        "tone": project.tone,
        "created_at": now,
        "sketch_path": None,
        "model_path": None,
        "model_status": "pending",
    }
    
    projects_store[project_id] = project_data
    logger.info(f"Created project: {project_id}")
    return project_data

@router.post("/{project_id}/sketch", response_model=SketchUploadResponse)
async def upload_sketch(project_id: str, file: UploadFile = File(...)):
    """Upload a sketch for a project"""
    if project_id not in projects_store:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    try:
        file_ext = Path(file.filename).suffix
        filename = f"{project_id}_sketch{file_ext}"
        filepath = UPLOADS_DIR / filename
        
        with open(filepath, 'wb') as f:
            content = await file.read()
            f.write(content)
        
        projects_store[project_id]["sketch_path"] = str(filepath)
        
        logger.info(f"Uploaded sketch for project {project_id}: {filename}")
        
        return SketchUploadResponse(
            project_id=project_id,
            sketch_path=str(filepath),
            file_size=len(content),
        )
    except Exception as e:
        logger.error(f"Error uploading sketch: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload sketch: {str(e)}")

@router.post("/{project_id}/generate-3d", response_model=Model3DResponse)
async def generate_3d_model(project_id: str, background_tasks: BackgroundTasks):
    """Generate 3D model from sketch"""
    if project_id not in projects_store:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_store[project_id]
    
    if not project["sketch_path"]:
        raise HTTPException(status_code=400, detail="No sketch uploaded for this project")
    
    if project["model_status"] == "processing":
        raise HTTPException(status_code=400, detail="Model generation already in progress")
    
    if project["model_status"] == "completed":
        raise HTTPException(status_code=400, detail="Model already generated")
    
    try:
        project["model_status"] = "processing"
        task_id = str(uuid.uuid4())
        project["task_id"] = task_id
        
        background_tasks.add_task(
            generate_3d_background,
            project_id,
            project["sketch_path"],
        )
        
        logger.info(f"Started 3D generation for project {project_id}")
        
        return Model3DResponse(
            project_id=project_id,
            model_path=None,
            status="processing",
            task_id=task_id,
        )
    
    except Exception as e:
        logger.error(f"Error starting 3D generation: {e}")
        project["model_status"] = "failed"
        raise HTTPException(status_code=500, detail=f"Failed to start 3D generation: {str(e)}")

async def generate_3d_background(project_id: str, sketch_path: str):
    """Background task to generate 3D model"""
    try:
        logger.info(f"Background: Starting 3D generation for {project_id}")
        
        result = await convert_sketch_to_3d(
            Path(sketch_path),
            MODELS_DIR,
        )
        
        if result:
            projects_store[project_id]["model_path"] = result["model_path"]
            projects_store[project_id]["model_status"] = "completed"
            logger.info(f"Background: 3D model completed for {project_id}")
        else:
            projects_store[project_id]["model_status"] = "failed"
            logger.error(f"Background: 3D model failed for {project_id}")
    
    except Exception as e:
        logger.error(f"Background: Error in 3D generation: {e}")
        projects_store[project_id]["model_status"] = "failed"

@router.get("/{project_id}/model-status", response_model=Model3DResponse)
async def get_model_status(project_id: str):
    """Get 3D model generation status"""
    if project_id not in projects_store:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_store[project_id]
    
    return Model3DResponse(
        project_id=project_id,
        model_path=project.get("model_path"),
        status=project.get("model_status", "pending"),
        task_id=project.get("task_id"),
    )

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str):
    """Get a project by ID"""
    if project_id not in projects_store:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return projects_store[project_id]

@router.get("", response_model=list[ProjectResponse])
async def list_projects():
    """List all projects"""
    return list(projects_store.values())
