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

class ProjectEntry(BaseModel):
    """Data received to create a new project and its first branch."""
    name: str
    owner_id: UUID
    public: bool
    daw: str
    genre: Optional[str]
    description: Optional[str]
    bpm: Optional[float]
    key: Optional[str]

class ProjectResponse(BaseModel):
    """The successful response containing the IDs of the created entities."""
    project_id: int
    branch_id: int
    commit_id: int
    message: str

class CommitEntry(BaseModel):
    """Data required from the client to create a new commit and its file list."""
    project_id: int
    owner_id: UUID
    message: str
    branch_id: int

class CommitResponse(BaseModel):
    """The successful response for the /commit endpoint."""
    commit_id: List[CommitEntry]
    total: int
    has_more: bool

class CommitHistory(BaseModel):
    """The successful response for the /commit endpoint."""
    commit_id: int
    message: str
    timestamp: datetime
    author: str

class CommitHistoryResponse(BaseModel):
    commits: List[CommitHistory]
    total: int
    has_more: bool

class Branch(BaseModel):
    """Data received to create a new branch."""
    project_id: int
    public: bool
    user_created: UUID
    name: str

class Collaborator(BaseModel):
    proj_id: int
    user_id: UUID
    role: str

class FileMap(BaseModel):
    """Represents a single file and its content hash (for the 'files' table)."""
    name: str # The path/name of the file
    hash: str # The content-addressable storage hash
    commit_id: int

@app.post(
    "/create-project",
    status_code=status.HTTP_201_CREATED,
    tags=["Project Management"]
)
async def create_project_entry(
    project_data: ProjectEntry,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        # Project Data preparation for entry
        insert_project = {
            "name": project_data.name,
            "owner_id": str(project_data.owner_id),
            "public": project_data.public,
            "daw": project_data.daw,
            "genre": project_data.genre,
            "description": project_data.description,
            "bpm": project_data.bpm,
            "key": project_data.key
        }
        
        # Project input to table
        project_response = supabase.table("projects").insert(
            insert_project, 
            returning="representation"
        ).execute()

        if not project_response.data:
            raise ValueError("Supabase failed to return the new project ID.")

        # Receive Project ID that Supabase Created
        new_project_id = project_response.data[0]['id']

        insert_branch = {
            "project_id": new_project_id,
            "user_created": str(project_data.owner_id),
            "name": "main"
        }
        
        branch_response = supabase.table("branches").insert(
            insert_branch, 
            returning="representation"
        ).execute()

        if not branch_response.data:
            raise ValueError("Supabase failed to return the new branch ID.")
            
        new_branch_id = branch_response.data[0]['id']
        
        return {
            "success": True,
            "project_id": new_project_id,
            "branch_id": new_branch_id,
            "message": "Project and Branch Initialized Successfully"
        }

    except Exception as e:
        print(f"Error inserting project file: {e}")
        # Return a 400 Bad Request if validation or foreign key constraints fail
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to insert project file: {e}"
        )

@app.post(
    "/commit",
    status_code=status.HTTP_201_CREATED,
    tags=["Commit Management"]
)
async def commit_entry(
    commit_data: CommitEntry,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        insert_commit = {
            "project_id": commit_data.project_id,
            "owner_id": str(commit_data.owner_id),
            "message": commit_data.message,
            "branch_id": commit_data.branch_id
        }

        commit_response = supabase.table("commits").insert(
            insert_commit, 
            returning="representation"
        ).execute()

        if not commit_response.data:
            raise ValueError("Supabase failed to return the new commit ID.")
            
        new_commit_id = commit_response.data[0]['id']

        return {
            "success": True,
            "commit_id": new_commit_id,
            "message": "Commit Initialized Successfully"
        }

    except Exception as e:
        print(f"Error inserting commit file: {e}")
        # Return a 400 Bad Request if validation or foreign key constraints fail
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to insert commit file: {e}"
        )
    
#Helper Function
def get_total_count(branch_id: str, supabase: Client = Depends(get_supabase_client)) -> int:
    """Helper to get the total count of commits for a given branch_id."""
    try:
        response = supabase.table("commits").select("*", count="exact").eq("branch_id", branch_id).limit(0).execute()
        return response.count if response.count is not None else 0
    except Exception as e:
        # Log the error and raise an HTTPException for the API
        print(f"Error fetching total count from Supabase: {e}")
        raise HTTPException(status_code=500, detail="Database error while counting records")

@app.get(
    "/get_commit_history/{branch_id}",
    response_model=CommitHistoryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Commit Management"]
)
async def commit_history(
    branch_id: int,
    limit: int = 50,
    offset: int = 0,
    supabase: Client = Depends(get_supabase_client)
):
    range_start = offset
    range_end = offset + limit - 1

    try:
        total_count = get_total_count(branch_id, supabase)
        
        # If there are no commits, return an empty list immediately
        if total_count == 0:
            return CommitHistoryResponse(commits=[], total=0, has_more=False)

        response = (
            supabase.table("commits")
            .select("id, message, timestamp, owner_id")
            .eq("branch_id", branch_id)
            .order("timestamp", desc=True)
            .range(range_start, range_end) # Apply pagination
            .execute()
        )

        commits_data = response.data

        formatted_commits = [
            CommitHistory(
                commit_id = c['id'],
                message = c['message'],
                timestamp = c['timestamp'],
                author = c['owner_id']
            )
            for c in commits_data
        ]

        # 3. Get total count for pagination metadata
        has_more = (offset + len(commits_data)) < total_count

        return CommitHistoryResponse(
            commits=formatted_commits,
            total=total_count,
            has_more=has_more
        )
    except HTTPException as e:
        # Re-raise exceptions from the helper function
        raise e
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {e}")