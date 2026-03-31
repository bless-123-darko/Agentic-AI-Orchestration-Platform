"""Chroma wrapper: store, query by namespace (project + optional run_id)."""

from uuid import uuid4
import chromadb
from core.config import settings


def _collection_name(project_id: str, run_id: str | None) -> str:
    name = f"p_{project_id.replace('-', '_')}"
    if run_id:
        name += f"_r_{run_id.replace('-', '_')}"
    return name[:512]


class ChromaMemory:
    def __init__(self, project_id: str, run_id: str | None = None):
        self.project_id = project_id
        self.run_id = run_id
        self.collection_name = _collection_name(project_id, run_id)
        url = settings.CHROMA_URL.replace("http://", "").replace("https://", "").rstrip("/")
        parts = url.split(":")
        host = parts[0] or "localhost"
        port = int(parts[1]) if len(parts) > 1 else 8000
        self._client = chromadb.HttpClient(host=host, port=port)

    def _get_collection(self):
        return self._client.get_or_create_collection(name=self.collection_name)

    def store(self, text: str, metadata: dict | None = None) -> str:
        uid = str(uuid4())
        coll = self._get_collection()
        coll.add(ids=[uid], documents=[text], metadatas=[metadata or {}])
        return uid

    def query(self, question: str, top_k: int = 5) -> list[dict]:
        coll = self._get_collection()
        result = coll.query(query_texts=[question], n_results=top_k)
        results = []
        if result and result.get("documents") and result["documents"][0]:
            for i, doc in enumerate(result["documents"][0]):
                meta = (result.get("metadatas") or [[]])[0][i] if result.get("metadatas") else {}
                results.append({"text": doc, "metadata": meta})
        return results

    def count(self) -> int:
        coll = self._get_collection()
        return coll.count()
