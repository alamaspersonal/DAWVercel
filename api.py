from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
import json

app = FastAPI()

class User(BaseModel):
    uid: str
    role: int
    
    # Roles exist to limit access to repository 
    #Owner (Full Access),
    #Editor (Can access and merge to main), 
    #Collaborator (Can Make changes in seperate branch), 

class Branch(BaseModel):
    branch_name: str
    commit_id: str
    timestamp: str
    message: str

class LogFile(BaseModel):
    project_name: str
    project_genre: Optional[str]
    project_path: str
    daw: str
    public: bool
    current_branch: str
    owner: str
    collaborators: list[str]
    branches: list[Branch]