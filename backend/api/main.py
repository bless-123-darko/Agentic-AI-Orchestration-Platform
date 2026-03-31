from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.router import api_router
from api.ws.routes import router as ws_router

app = FastAPI(
    title="Agentic AI Orchestration Platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router, prefix="/ws", tags=["ws"])


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
