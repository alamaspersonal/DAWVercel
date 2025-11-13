from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional, Dict
from dotenv import load_dotenv
from supabase import create_client, Client
from uuid import UUID
from datetime import datetime
import os
from urllib.parse import quote
from botocore.client import Config
from api_models import (
    BranchDetail, Project, ProjectEntry, ProjectResponse, UserProject, UserProjectsResponse,
    CommitEntry, CommitResponse, CommitHistory, CommitHistoryResponse,
    Collaborator, CollaboratorInfo, CollaboratorResponse,
    FileMap, FileUpload
)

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

"""
Project Management Endpoints
"""

#Endpoint for initializing a project that also creates a main branch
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

#Get Projects under Owner ID
@app.get(
    "/projects_owner/{owner_id}",
    status_code=status.HTTP_201_CREATED,
    tags=["Commit Management"],
    response_model=UserProjectsResponse
)
async def get_project_by_owner(
    owner_id: str,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        project_response = (
                supabase.table("projects")
                .select("id, name, created_at")
                .eq("owner_id", owner_id)
                .execute()
            )

        if not project_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"No projects found for owner ID {owner_id}."
            )

        projects_with_commits = []
            
        for project in project_response.data:
            project_id = project['id']
            project_name = project['name']

            commit_response = (
                supabase.table("commits")
                .select("timestamp")
                .eq("project_id", project_id)
                .order("timestamp", desc=True)
                .limit(1)
                .execute()
            )

            latest_timestamp = project['created_at']
            if commit_response.data:
                latest_timestamp = commit_response.data[0]['timestamp']
            
            projects_with_commits.append(
                UserProject(
                    project_id=project_id,
                    project_name=project_name,
                    role="owner",
                    last_updated=latest_timestamp
                )
            )

        return UserProjectsResponse(projects=projects_with_commits)

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error retrieving project data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal Server Error: Failed to retrieve project for user"
        )
    

#Get Projects under User ID collaborator
@app.get(
    "/shared_projects/{user_id}",
    status_code=status.HTTP_201_CREATED,
    tags=["Commit Management"],
    response_model=UserProjectsResponse
)
async def get_project_by_user(
    user_id: str,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        collaborators_response = (
                supabase.table("collaborators")
                .select("proj_id, role")
                .eq("user_id", user_id)
                .execute()
            )

        if not collaborators_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"No projects found for collaborator."
            )

        projects_with_commits = []
            
        for collaborator in collaborators_response.data:
            project_id = collaborator['proj_id']
            user_id = collaborator['user_id']
            role = collaborator['role']

            project_response = (
                supabase.table("project")
                .select("name, created_at")
                .eq("id", project_id)
                .limit(1)
                .execute()
            )

            if project_response.data:
                project_name = project_response.data[0]['name']

            commit_response = (
                supabase.table("commits")
                .select("timestamp")
                .eq("project_id", project_id)
                .order("timestamp", desc=True)
                .limit(1)
                .execute()
            )

            latest_timestamp = project_response.data[0]['created_at']
            if commit_response.data:
                latest_timestamp = commit_response.data[0]['timestamp']
            
            projects_with_commits.append(
                UserProject(
                    project_id=project_id,
                    project_name=project_name,
                    role=role,
                    last_updated=latest_timestamp
                )
            )

        return UserProjectsResponse(projects=projects_with_commits)

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error retrieving project data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal Server Error: Failed to retrieve project for user"
        )

#Get Project with project id
@app.get(
    "/get_project/{project_id}",
    status_code=status.HTTP_201_CREATED,
    tags=["Project Management"]
)
async def get_project(
    project_id: int,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        # Fetch Project Metadata
        project_response = (
            supabase.table("projects")
            .select("id, name, genre, daw, public, description, bpm, key, owner_id")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not project_response.data:
            raise HTTPException(status_code=404, detail=f"Project with ID {project_id} not found.")

        project_data = project_response.data[0]
        
        # Fetch Project Branches
        branches_response = (
            supabase.table("branches")
            .select("id, name") 
            .eq("project_id", project_id)
            .order("created_at", desc=False)
            .execute()
        )
        
        set_branches = branches_response.data if branches_response.data else []
        final_branches = []

        # Iterate over branches and fetch all commits using the commit_history function
        for branch_data in set_branches:
            branch_id = branch_data['id']
            branch_name = branch_data['name']

            commit_response = await commit_history(
                branch_id=branch_id,
                limit=1000000, # Large limit to fetch full history
                offset=0,
                supabase=supabase 
            )
            
            commit_history_list = commit_response.commits

            # Construct the new BranchDetail object
            final_branches.append(
                BranchDetail(
                    name=branch_name,
                    commits=commit_history_list
                )
            )
        
        # Return as Project
        return Project(
            **project_data,
            branches=final_branches
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error retrieving project data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal Server Error: Failed to retrieve project {project_id}"
        )


"""
Commit Management Function
"""


#Endpoint for adding a commit to 'commits' table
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
        branch_response = (
            supabase.table("branches")
            .select("id")
            .eq("name", commit_data.branch_name)
            .eq("project_id", commit_data.project_id)
            .execute()
        )

        branch_id = None
        if(branch_response):
            branch_id = branch_response.data[0]["id"]
        else:
            raise HTTPException(status_code=404, detail=f"BranchID not Found")

        insert_commit = {
            "project_id": commit_data.project_id,
            "owner_id": str(commit_data.owner_id),
            "message": commit_data.message,
            "branch_id": branch_id
        }

        commit_response = supabase.table("commits").insert(
            insert_commit,
            returning="representation"
        ).execute()

        if not commit_response.data:
            raise ValueError("Supabase failed to return the new commit ID.")
            
        new_commit_id = commit_response.data[0]['id']

        files_to_upload = []
        bucket_name = "hashes"
        expiration_seconds = 60

        for file in commit_data.file_hashes:

            insert_file = {
                "path": file.path,
                "hash": file.hash,
                "commit_id": new_commit_id
            }
            
            in_files = (
                supabase.table("files")
                .select("hash, path")
                .eq("hash", file.hash)
                .execute()
            )

            #If the hash is already in storage
            if not in_files.data:

                files_to_upload.append(
                    FileMap(
                        path=file.path,
                        hash=file.hash,
                    )
                )

            file_response = supabase.table("files").insert(
                insert_file,
                returning="representation"
            ).execute()

            if not file_response.data:
                raise ValueError("Supabase failed to return the new file.")

        return {
            "success": True,
            "commit_id": new_commit_id,
            "files_to_upload": files_to_upload
        }

    except Exception as e:
        print(f"Error inserting commit file: {e}")
        # Return a 400 Bad Request if validation or foreign key constraints fail
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to insert commit file: {e}"
        )
    
#Helper Function that gets total number of commits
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
    

# Collaborator Endpoints
    
#Add collaborator
    
@app.post(
    "/add_collaborator/{project_id}",
    status_code=status.HTTP_201_CREATED,
    tags=["Collaborator Management"]
)
async def add_collab(
    project_id: int,
    collab: Collaborator,
    supabase: Client = Depends(get_supabase_client)
):
    try:

        insert_collab = {
            "proj_id": collab.proj_id,
            "user_id": str(collab.user_id),
            "role": collab.role,
        }

        collab_response = supabase.table("collaborators").insert(
            insert_collab,
            returning="representation"
        ).execute()

        if not collab_response.data:
            raise ValueError("Supabase failed to add Collaborator.")

        return {
            "success": True,
            "message": "Project shared successfully"
        }

    except Exception as e:
        print(f"Error inserting commit file: {e}")
        # Return a 400 Bad Request if validation or foreign key constraints fail
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add collaborator: {e}"
        )


#Get Collaborators
@app.get(
    "/get_collaborators/{project_id}",
    response_model=CollaboratorResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Collaborator Management"]
)
async def get_collabs(
    project_id: int,
    supabase: Client = Depends(get_supabase_client)
):
    try:
        collab_response = (
            supabase.table("collaborators")
            .select("user_id, role")
            .eq("proj_id", project_id)
            .execute()
        )

        collaborators = []
            
        for collaborator in collab_response.data:
            user_id = collaborator['user_id']
            role = collaborator['role']

            user_response = (
                supabase.table("users")
                .select("username")
                .eq("id", user_id)
                .limit(1)
                .execute()
            )

            username = user_response.data[0]['username']
            
            collaborators.append(
                CollaboratorInfo(
                    user_id=user_id,
                    username=username,
                    role=role
                )
            )

        return CollaboratorResponse(collaborators=collaborators)
            
    except HTTPException as e:
        # Re-raise exceptions from the helper function
        raise e
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {e}")