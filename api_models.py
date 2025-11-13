from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl
import urllib

# --- Project Data Models ---

class ProjectEntry(BaseModel):
    """Data received to create a new project and its first branch."""
    name: str
    owner_id: UUID
    public: bool
    daw: str
    genre: Optional[str] = None
    description: Optional[str] = None
    bpm: Optional[float] = None
    key: Optional[str] = None

class Project(BaseModel):
    """Project model that mirrors table in Supabase and includes branches."""
    # Note: If this model is used as a response, you might need Field(alias="id")
    # if the database column is named 'id' but the model uses 'project_id'.
    project_id: int = Field(alias="id")
    name: str
    owner_id: UUID
    public: bool
    daw: str
    genre: Optional[str]
    description: Optional[str]
    bpm: Optional[float]
    key: Optional[str]
    branches: List[BranchDetail] = [] # Note: Relies on BranchDetail being defined first


class ProjectResponse(BaseModel):
    """The successful response containing the IDs of the created entities."""
    project_id: int = Field(alias="id")
    branch_id: int
    message: str

class UserProject(BaseModel):
    project_id: int
    project_name: str
    role: str
    last_updated: str

class UserProjectsResponse(BaseModel):
    projects: List[UserProject]

# --- Branch Data Models ---

class BranchDetail(BaseModel):
    """Simplified branch details including its commit history."""
    name: str
    commits: List[CommitHistory] = Field(default_factory=list)

class BranchEntry(BaseModel):
    """Data received to create a new branch."""
    project_id: int
    public: bool
    user_created: UUID
    name: str


# --- Commit Data Models ---

class CommitEntry(BaseModel):
    """Data required from the client to create a new commit and its file list."""
    project_id: int
    owner_id: UUID
    message: str
    branch_name: str
    file_hashes: List[FileMap]

class CommitResponse(BaseModel):
    """The successful response for the /commit endpoint."""
    # NOTE: This model definition is inconsistent with the endpoint's return type (int)
    commit_id: List[CommitEntry]
    total: int
    has_more: bool

class CommitHistory(BaseModel):
    """Model for a single commit object (matching your desired output)."""
    commit_id: int
    message: str
    timestamp: datetime
    author: str # Note: This should ideally be UUID for consistency with owner_id

class CommitHistoryResponse(BaseModel):
    commits: List[CommitHistory]
    total: int
    has_more: bool


# --- Collaborator Data Models ---

class Collaborator(BaseModel):
    proj_id: int
    user_id: UUID
    role: str

class CollaboratorInfo(BaseModel):
    user_id: UUID
    username: str
    role: str

class CollaboratorResponse(BaseModel):
    collaborators: List[CollaboratorInfo]


# --- Filemap Data Models ---

class FileMap(BaseModel):
    """Represents a single file and its content hash (for the 'files' table)."""
    path: str # The path/name of the file
    hash: str # The content-addressable storage hash

class FileUpload(BaseModel):
    """Represents a single file and its content hash (for the 'files' table)."""
    path: str # The path/name of the file
    hash: str # The content-addressable storage hash
    presigned_url: HttpUrl