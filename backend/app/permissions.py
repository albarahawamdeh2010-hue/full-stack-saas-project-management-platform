from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Membership, Project

ROLE_LEVEL = {"viewer": 1, "member": 2, "admin": 3, "owner": 4}

def require_project_role(db: Session, project_id: int, user_id: int, minimum: str = "viewer") -> Membership:
    membership = db.scalar(select(Membership).where(Membership.project_id == project_id, Membership.user_id == user_id))
    if not membership or ROLE_LEVEL.get(membership.role, 0) < ROLE_LEVEL[minimum]:
        raise HTTPException(status_code=403, detail="Insufficient project permissions")
    return membership

def require_project(db: Session, project_id: int, user_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    require_project_role(db, project_id, user_id)
    return project
