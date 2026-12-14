from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import Base, engine, get_db

# For a small project we create tables on startup. In a bigger one you'd use Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version=settings.app_version)

# Exposes /metrics in Prometheus format (request counts, latency histograms, etc.)
Instrumentator().instrument(app).expose(app, include_in_schema=False)


@app.get("/health", tags=["ops"])
def health(db: Session = Depends(get_db)):
    """Used by the load balancer and Docker healthcheck. Fails if the database is unreachable."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as err:
        raise HTTPException(status_code=503, detail="database unavailable") from err
    return {"status": "ok", "version": settings.app_version, "environment": settings.environment}


@app.post("/tasks", response_model=schemas.TaskOut, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: schemas.TaskCreate, db: Session = Depends(get_db)):
    task = models.Task(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.get("/tasks", response_model=list[schemas.TaskOut], tags=["tasks"])
def list_tasks(
    status_filter: schemas.Status | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = select(models.Task).order_by(models.Task.id)
    if status_filter:
        query = query.where(models.Task.status == status_filter)
    return db.scalars(query.limit(limit).offset(offset)).all()


@app.get("/tasks/stats", response_model=schemas.Stats, tags=["tasks"])
def task_stats(db: Session = Depends(get_db)):
    rows = db.execute(select(models.Task.status, func.count()).group_by(models.Task.status)).all()
    by_status = {s: 0 for s in ("todo", "in_progress", "done")}
    by_status.update({s: c for s, c in rows})
    return {"total": sum(by_status.values()), "by_status": by_status}


def _get_or_404(db: Session, task_id: int) -> models.Task:
    task = db.get(models.Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    return task


@app.get("/tasks/{task_id}", response_model=schemas.TaskOut, tags=["tasks"])
def get_task(task_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, task_id)


@app.patch("/tasks/{task_id}", response_model=schemas.TaskOut, tags=["tasks"])
def update_task(task_id: int, payload: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = _get_or_404(db, task_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, task_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
