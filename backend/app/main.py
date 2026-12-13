from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, desc
from sqlalchemy.orm import Session
import jwt
from app.config import settings
from app.database import get_db
from app.models import User, Project, Membership, Task, Comment, Activity, Notification, RefreshToken
from app.schemas import UserCreate, UserLogin, UserOut, TokenPair, ProjectCreate, ProjectOut, TaskCreate, TaskUpdate, TaskOut, CommentCreate, CommentOut
from app.security import hash_password, verify_password, create_token, decode_token
from app.dependencies import current_user
from app.permissions import require_project, require_project_role
from app.realtime import manager

app = FastAPI(title="FlowForge API", version="0.1.0", description="Project management SaaS API")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def issue_pair(user: User, db: Session) -> TokenPair:
    access, _ = create_token(user.id, "access", timedelta(minutes=settings.access_token_minutes))
    refresh, jti = create_token(user.id, "refresh", timedelta(days=settings.refresh_token_days))
    db.add(RefreshToken(user_id=user.id, token_jti=jti, expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)))
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)

@app.get("/health")
def health():
    return {"status": "ok", "service": "flowforge-api"}

@app.post("/api/auth/register", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=email, full_name=payload.full_name, password_hash=hash_password(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    return user

@app.post("/api/auth/login", response_model=TokenPair)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return issue_pair(user, db)

@app.post("/api/auth/refresh", response_model=TokenPair)
def refresh(payload: dict, db: Session = Depends(get_db)):
    token = payload.get("refresh_token")
    if not isinstance(token, str):
        raise HTTPException(status_code=422, detail="refresh_token is required")
    try:
        claims = decode_token(token, "refresh")
        stored = db.scalar(select(RefreshToken).where(RefreshToken.token_jti == claims["jti"]))
        if not stored or stored.revoked or stored.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
            raise HTTPException(status_code=401, detail="Refresh token revoked or expired")
        stored.revoked = True
        user = db.get(User, int(claims["sub"]))
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="Inactive account")
        return issue_pair(user, db)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@app.post("/api/auth/logout", status_code=204)
def logout(payload: dict, db: Session = Depends(get_db), user: User = Depends(current_user)):
    token = payload.get("refresh_token")
    if token:
        try:
            claims = decode_token(token, "refresh")
            row = db.scalar(select(RefreshToken).where(RefreshToken.token_jti == claims["jti"], RefreshToken.user_id == user.id))
            if row: row.revoked = True; db.commit()
        except jwt.InvalidTokenError:
            pass
    return None

@app.get("/api/users/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

@app.post("/api/projects", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    project = Project(name=payload.name, description=payload.description, owner_id=user.id)
    db.add(project); db.flush()
    db.add(Membership(user_id=user.id, project_id=project.id, role="owner"))
    db.add(Activity(project_id=project.id, actor_id=user.id, action="project.created", detail=project.name))
    db.commit(); db.refresh(project)
    return project

@app.get("/api/projects", response_model=list[ProjectOut])
def list_projects(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.scalars(select(Project).join(Membership).where(Membership.user_id == user.id).order_by(desc(Project.created_at)).offset(skip).limit(limit)).all()

@app.delete("/api/projects/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    project = require_project(db, project_id, user.id)
    require_project_role(db, project_id, user.id, "admin")
    db.delete(project); db.commit()
    return None

@app.post("/api/projects/{project_id}/members/{user_id}", status_code=201)
def add_member(project_id: int, user_id: int, role: str = "member", db: Session = Depends(get_db), actor: User = Depends(current_user)):
    require_project_role(db, project_id, actor.id, "admin")
    if role not in {"admin", "member", "viewer"}:
        raise HTTPException(status_code=422, detail="Invalid role")
    target = db.get(User, user_id)
    if not target: raise HTTPException(status_code=404, detail="User not found")
    existing = db.scalar(select(Membership).where(Membership.project_id == project_id, Membership.user_id == user_id))
    if existing: raise HTTPException(status_code=409, detail="User already belongs to project")
    db.add(Membership(project_id=project_id, user_id=user_id, role=role))
    db.add(Notification(user_id=user_id, message=f"You were added to project {project_id}"))
    db.commit()
    return {"status": "member added", "role": role}

@app.post("/api/projects/{project_id}/tasks", response_model=TaskOut, status_code=201)
def create_task(project_id: int, payload: TaskCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_project_role(db, project_id, user.id, "member")
    if payload.priority not in {"low", "medium", "high", "urgent"}: raise HTTPException(status_code=422, detail="Invalid priority")
    if payload.assignee_id:
        require_project_role(db, project_id, payload.assignee_id, "viewer")
    task = Task(project_id=project_id, **payload.model_dump())
    db.add(task); db.flush()
    db.add(Activity(project_id=project_id, actor_id=user.id, action="task.created", detail=task.title))
    db.commit(); db.refresh(task)
    return task

@app.get("/api/projects/{project_id}/tasks", response_model=list[TaskOut])
def list_tasks(project_id: int, status: str | None = None, skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_project(db, project_id, user.id)
    query = select(Task).where(Task.project_id == project_id)
    if status: query = query.where(Task.status == status)
    return db.scalars(query.order_by(desc(Task.created_at)).offset(skip).limit(limit)).all()

@app.patch("/api/tasks/{task_id}", response_model=TaskOut)
async def update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(Task, task_id)
    if not task: raise HTTPException(status_code=404, detail="Task not found")
    require_project_role(db, task.project_id, user.id, "member")
    changes = payload.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] not in {"todo", "in_progress", "done"}: raise HTTPException(status_code=422, detail="Invalid status")
    if "priority" in changes and changes["priority"] not in {"low", "medium", "high", "urgent"}: raise HTTPException(status_code=422, detail="Invalid priority")
    if changes.get("assignee_id") is not None: require_project_role(db, task.project_id, changes["assignee_id"], "viewer")
    for key, value in changes.items(): setattr(task, key, value)
    db.add(Activity(project_id=task.project_id, actor_id=user.id, action="task.updated", detail=task.title))
    db.commit(); db.refresh(task)
    await manager.broadcast(task.project_id, {"type": "task.updated", "task_id": task.id})
    return task

@app.post("/api/tasks/{task_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(task_id: int, payload: CommentCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(Task, task_id)
    if not task: raise HTTPException(status_code=404, detail="Task not found")
    require_project_role(db, task.project_id, user.id, "member")
    comment = Comment(task_id=task_id, author_id=user.id, body=payload.body)
    db.add(comment)
    db.add(Activity(project_id=task.project_id, actor_id=user.id, action="comment.added", detail=f"Task {task_id}"))
    db.commit(); db.refresh(comment)
    return comment

@app.get("/api/projects/{project_id}/activity")
def list_activity(project_id: int, skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_project(db, project_id, user.id)
    rows = db.scalars(select(Activity).where(Activity.project_id == project_id).order_by(desc(Activity.created_at)).offset(skip).limit(limit)).all()
    return [{"id": r.id, "actor_id": r.actor_id, "action": r.action, "detail": r.detail, "created_at": r.created_at} for r in rows]

@app.get("/api/notifications")
def notifications(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(desc(Notification.created_at)).limit(50)).all()
    return [{"id": n.id, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in rows]

@app.websocket("/ws/projects/{project_id}")
async def project_socket(websocket: WebSocket, project_id: int, token: str):
    try:
        claims = decode_token(token, "access")
        db = next(get_db())
        require_project(db, project_id, int(claims["sub"]))
    except Exception:
        await websocket.close(code=1008); return
    await manager.connect(project_id, websocket)
    try:
        while True: await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(project_id, websocket)
    finally:
        db.close()
