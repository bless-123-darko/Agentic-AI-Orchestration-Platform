"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { projectsApi, workflowsApi } from "@/lib/api";

export default function ProjectPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const projectId = params.projectId as string;

  const { data: project, isLoading: projectLoading } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => projectsApi.get(projectId),
    enabled: !!projectId,
  });

  const { data: workflows = [], isLoading: workflowsLoading } = useQuery({
    queryKey: ["workflows", projectId],
    queryFn: () => workflowsApi.list(projectId),
    enabled: !!projectId,
  });

  const createWorkflow = useMutation({
    mutationFn: (name: string) => workflowsApi.create(projectId, name),
    onSuccess: (w) => {
      queryClient.invalidateQueries({ queryKey: ["workflows", projectId] });
      router.push("/workflow/" + w.id);
    },
  });

  if (projectLoading || !project) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-gray-500">Loading...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b bg-white px-4 py-3 flex justify-between items-center">
        <Link href="/dashboard" className="text-indigo-600 hover:text-indigo-800">
          Back to dashboard
        </Link>
      </header>
      <main className="p-6 max-w-4xl mx-auto">
        <h1 className="text-2xl font-semibold text-gray-900 mb-2">{project.name}</h1>
        <h2 className="text-lg font-medium text-gray-700 mb-4">Workflows</h2>
        {workflowsLoading ? (
          <p className="text-gray-500">Loading workflows...</p>
        ) : (
          <ul className="space-y-2">
            {workflows.map((w) => (
              <li key={w.id}>
                <Link
                  href={"/workflow/" + w.id}
                  className="block rounded-lg border bg-white p-4 hover:bg-gray-50"
                >
                  {w.name} (v{w.version})
                </Link>
              </li>
            ))}
          </ul>
        )}
        <button
          type="button"
          onClick={() => createWorkflow.mutate("New workflow")}
          disabled={createWorkflow.isPending}
          className="mt-4 rounded-md bg-indigo-600 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          Add workflow
        </button>
      </main>
    </div>
  );
}
