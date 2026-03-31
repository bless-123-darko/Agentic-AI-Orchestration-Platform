from fastapi import APIRouter

from api.auth.routes import router as auth_router
from api.projects.routes import router as projects_router
from api.workflows.routes import router as workflows_router
from api.runs.routes import router as runs_router
from api.memory.routes import router as memory_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(projects_router, prefix="/projects", tags=["projects"])
api_router.include_router(workflows_router, prefix="/workflows", tags=["workflows"])
api_router.include_router(runs_router, prefix="/runs", tags=["runs"])
api_router.include_router(memory_router, prefix="/memory", tags=["memory"])
