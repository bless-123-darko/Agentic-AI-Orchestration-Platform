"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import type { Node, Edge } from "@xyflow/react";
import { workflowsApi } from "@/lib/api";
import { WorkflowCanvas } from "@/components/canvas/WorkflowCanvas";

export default function WorkflowPage() {
  const params = useParams();
  const queryClient = useQueryClient();
  const workflowId = params.workflowId as string;

  const { data: workflow, isLoading } = useQuery({
    queryKey: ["workflow", workflowId],
    queryFn: () => workflowsApi.get(workflowId),
    enabled: !!workflowId,
  });

  const updateWorkflow = useMutation({
    mutationFn: (def: { nodes: Node[]; edges: Edge[] }) =>
      workflowsApi.update(workflowId, { definition: def }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workflow", workflowId] });
    },
  });

  if (isLoading || !workflow) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-gray-500">Loading...</p>
      </div>
    );
  }

  const def = workflow.definition as { nodes?: Node[]; edges?: Edge[] };
  const initialNodes = def.nodes ?? [];
  const initialEdges = def.edges ?? [];

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="border-b bg-white px-4 py-3 flex justify-between items-center">
        <Link
          href={"/projects/" + workflow.project_id}
          className="text-indigo-600 hover:text-indigo-800"
        >
          Back to project
        </Link>
        <h1 className="text-xl font-semibold">{workflow.name}</h1>
      </header>
      <main className="flex-1 min-h-0">
        <WorkflowCanvas
          initialNodes={initialNodes}
          initialEdges={initialEdges}
          onSave={(nodes, edges) => updateWorkflow.mutate({ nodes, edges })}
          readOnly={false}
        />
      </main>
    </div>
  );
}
