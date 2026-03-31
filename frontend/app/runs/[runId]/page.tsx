"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { runsApi, workflowsApi, type Run } from "@/lib/api";
import { createRunWebSocket } from "@/lib/ws";
import { WorkflowCanvas } from "@/components/canvas/WorkflowCanvas";
import type { Node, Edge } from "@xyflow/react";

type RunEvent = { type: string; node_id?: string; status?: string; token_usage?: { total_tokens?: number } };

export default function RunPage() {
  const params = useParams();
  const runId = params.runId as string;
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [nodeStatus, setNodeStatus] = useState<Record<string, string>>({});

  const { data: run } = useQuery<Run>({
    queryKey: ["run", runId],
    queryFn: () => runsApi.get(runId),
    enabled: !!runId,
    refetchInterval: (query) =>
      query.state.data?.status === "running" || query.state.data?.status === "awaiting_approval"
        ? 2000
        : false,
  });

  const workflowId = run?.workflow_id;
  const { data: workflow } = useQuery({
    queryKey: ["workflow", workflowId],
    queryFn: () => workflowsApi.get(workflowId!),
    enabled: !!workflowId,
  });

  useEffect(() => {
    if (!runId) return;
    const ws = createRunWebSocket(
      runId,
      (ev) => {
        const event = ev as RunEvent;
        setEvents((e) => [...e, event]);
        const nid = event.node_id;
        const st = event.status;
        if (nid != null && st != null) setNodeStatus((s) => ({ ...s, [nid]: st }));
      },
      () => {}
    );
    return () => ws.close();
  }, [runId]);

  const def = workflow?.definition as { nodes?: Node[]; edges?: Edge[] } | undefined;
  const initialNodes = def?.nodes ?? [];
  const initialEdges = def?.edges ?? [];

  const totalTokens = events.reduce((acc, e) => acc + (e.token_usage?.total_tokens ?? 0), 0);
  const elapsed = run?.started_at ? Math.round((Date.now() - new Date(run.started_at).getTime()) / 1000) : 0;

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="border-b bg-white px-4 py-3 flex justify-between items-center">
        <Link href="/dashboard" className="text-indigo-600 hover:text-indigo-800">Back</Link>
        <div className="flex gap-4 text-sm">
          <span>Status: {run?.status ?? "—"}</span>
          <span>Elapsed: {elapsed}s</span>
          <span>Tokens: {(totalTokens || run?.total_tokens) ?? "—"}</span>
          <span>Cost: ${run?.total_cost_usd ?? "0.00"}</span>
        </div>
      </header>
      <div className="flex-1 grid grid-cols-[1fr,320px] min-h-0">
        <div className="min-h-[400px] border-r">
          <WorkflowCanvas
            initialNodes={initialNodes}
            initialEdges={initialEdges}
            readOnly
          />
        </div>
        <div className="bg-white overflow-auto p-2">
          <h3 className="font-medium mb-2">Streaming log</h3>
          <ul className="text-xs space-y-1">
            {events.map((e, i) => (
              <li key={i}>{e.type} {e.node_id ?? ""} {e.status ?? ""}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
