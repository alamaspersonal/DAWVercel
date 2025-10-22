from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from dotenv import load_dotenv
from supabase import create_client, Client
import asyncio
import json
import os
import psycopg2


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

load_dotenv()

# Fetch variables
SUPABASE_URL: str = os.environ.get("ULR")
SUPABASE_KEY: str = os.environ.get("KEY")
supabase = create_client(SUPABASE_URL,SUPABASE_KEY)
