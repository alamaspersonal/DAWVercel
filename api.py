from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional, Dict
from dotenv import load_dotenv
from supabase import create_client, Client
from uuid import UUID
from datetime import datetime
import os


app = FastAPI()

load_dotenv()

# Fetch variables
SUPABASE_URL: str = os.environ.get("SUPABASE_URL")
SUPABASE_KEY: str = os.environ.get("SUPABASE_KEY")

if not SUPABASE_KEY or not SUPABASE_URL:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")
print(SUPABASE_KEY)

# Dependency function to initialize and provide the Supabase client
def get_supabase_client() -> Client:
    """Returns a Supabase client configured with the Service Role Key."""
    return create_client(SUPABASE_URL, SUPABASE_KEY)

class Collaborator(BaseModel):
    proj_id: int
    user_id: UUID
    role: str

class Project(BaseModel):
    """
    Data required from the client to initialize a new repository. 
    This is used by the /initialize-repo endpoint.
    """
    name: str
    public: bool
    #collaborators: Collaborator
    owner_id: UUID # The ID of the authenticated user (must exist in public.users)
    genre: Optional[str] = None
    daw: Optional[str] = None
    initial_commit_message: str

class ProjectResponse(BaseModel):
    """The successful response containing the IDs of the created entities."""
    project_id: int
    branch_id: int
    commit_id: int
    message: str

class FileMap(BaseModel):
    """Represents a single file and its content hash (for the 'files' table)."""
    name: str # The path/name of the file
    hash: str # The content-addressable storage hash

class Commit(BaseModel):
    """Data required from the client to create a new commit and its file list."""
    project_id: int
    branch_id: int
    user_id: UUID
    message: str
    timestamp: datetime

class CommitResponse(BaseModel):
    """The successful response for the /commit endpoint."""
    commit_id: int
    files_recorded: int
    message: str

class Project(BaseModel):
    """Data received to create a new project and its first branch."""
    name: str
    owner_id: UUID
    public: bool
    daw: str
    genre: Optional[str]
    description: Optional[str]
    bpm: Optional[float]
    key: Optional[str]

class Branch(BaseModel):
    """Data received to create a new branch."""
    created_at: datetime
    project_id: int
    public: bool
    user_created: UUID

@app.post(
    "/create-project",
    status_code=status.HTTP_201_CREATED,
    tags=["Project Management"]
)
async def create_project_entry(
    project_data: Project,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        insert_data = {
            "name": project_data.name,
            "owner_id": str(project_data.owner_id),
            "public": project_data.public,
            "daw": project_data.daw,
            "genre": project_data.genre,
            "description": project_data.description,
            "bpm": project_data.bpm,
            "key": project_data.key
        }
        
        project_response = supabase.table("projects").insert(
            insert_data, 
            returning="representation"
        ).execute()

        if not project_response.data:
            raise ValueError("Supabase failed to return the new project ID.")
            
        new_project_id = project_response.data[0]['id']
        
        return {"project_id": new_project_id}

    except Exception as e:
        print(f"Error inserting project file: {e}")
        # Return a 400 Bad Request if validation or foreign key constraints fail
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to insert project file. Ensure project_id, branch_id, and owner are valid UUIDs/IDs: {e}"
        )
