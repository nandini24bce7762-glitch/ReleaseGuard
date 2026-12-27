
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DeploymentRecord

app = FastAPI(
    title="ReleaseGuard API",
    description="An automated and reliable software delivery platform.",
    version="1.0.0"
)


class DeploymentCreate(BaseModel):
    application_name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)


@app.get("/")
def root():
    return {
        "message": "Welcome to ReleaseGuard",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.post("/deployments", status_code=201)
def create_deployment(
    deployment: DeploymentCreate,
    db: Session = Depends(get_db)
):
    record = DeploymentRecord(
        application_name=deployment.application_name,
        version=deployment.version,
        status="PENDING"
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "application_name": record.application_name,
        "version": record.version,
        "status": record.status,
        "created_at": record.created_at
    }


@app.get("/deployments")
def get_deployments(db: Session = Depends(get_db)):
    return db.query(DeploymentRecord).order_by(
        DeploymentRecord.id.desc()
    ).all()


@app.get("/deployments/{deployment_id}")
def get_deployment(
    deployment_id: int,
    db: Session = Depends(get_db)
):
    record = db.query(DeploymentRecord).filter(
        DeploymentRecord.id == deployment_id
    ).first()

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Deployment record not found"
        )

    return record
