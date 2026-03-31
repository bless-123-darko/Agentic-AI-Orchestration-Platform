from uuid import UUID
from fastapi import APIRouter, Depends, Query
from api.auth.deps import get_current_user
from api.projects.deps import get_project_viewer
from db.models import Project, User
from memory.chroma import ChromaMemory

router = APIRouter()


@router.get("/projects/{project_id}/chunks")
async def list_chunks(
    project_id: UUID,
    project: Project = Depends(get_project_viewer),
) -> list[dict]:
    mem = ChromaMemory(str(project_id))
    coll = mem._get_collection()
    # Chroma get() with limit to list some; full list may require pagination
    data = coll.get(limit=100)
    ids = data.get("ids", [])
    docs = data.get("documents", [])
    metadatas = data.get("metadatas", [])
    return [
        {"id": ids[i], "text": (docs[i] if docs else ""), "metadata": (metadatas[i] if metadatas else {})}
        for i in range(len(ids))
    ]


@router.get("/projects/{project_id}/search")
async def search_memory(
    project_id: UUID,
    q: str = Query(..., min_length=1),
    top_k: int = Query(5, ge=1, le=20),
    project: Project = Depends(get_project_viewer),
) -> list[dict]:
    mem = ChromaMemory(str(project_id))
    return mem.query(q, top_k=top_k)


@router.delete("/projects/{project_id}/chunks/{chunk_id}")
async def delete_chunk(
    project_id: UUID,
    chunk_id: str,
    project: Project = Depends(get_project_viewer),
) -> dict:
    mem = ChromaMemory(str(project_id))
    coll = mem._get_collection()
    coll.delete(ids=[chunk_id])
    return {"message": "Deleted"}


@router.get("/projects/{project_id}/memory/stats")
async def memory_stats(
    project_id: UUID,
    project: Project = Depends(get_project_viewer),
) -> dict:
    mem = ChromaMemory(str(project_id))
    n = mem.count()
    return {"chunk_count": n, "estimated_tokens": n * 50}
