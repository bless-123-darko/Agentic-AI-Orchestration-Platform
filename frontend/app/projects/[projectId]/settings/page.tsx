"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function ProjectSettingsPage() {
  const params = useParams();
  const projectId = params.projectId as string;

  const { data: stats } = useQuery({
    queryKey: ["memory-stats", projectId],
    queryFn: async () => {
      const r = await fetch(`${API_BASE}/api/memory/projects/${projectId}/memory/stats`, { credentials: "include" });
      if (!r.ok) return { chunk_count: 0, estimated_tokens: 0 };
      return r.json();
    },
    enabled: !!projectId,
  });

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b bg-white px-4 py-3">
        <Link href={"/projects/" + projectId} className="text-indigo-600 hover:text-indigo-800">
          Back to project
        </Link>
      </header>
      <main className="p-6 max-w-2xl">
        <h1 className="text-xl font-semibold mb-4">Agent Memory</h1>
        <p className="text-gray-600 mb-4">
          Chunk count: {stats?.chunk_count ?? 0}. Estimated tokens: {stats?.estimated_tokens ?? 0}.
        </p>
        <p className="text-sm text-gray-500">Search and delete memory from the API: GET /api/memory/projects/:id/search?q=...</p>
      </main>
    </div>
  );
}
