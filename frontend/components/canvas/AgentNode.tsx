import type { Node, NodeProps } from "@xyflow/react";
import type { AgentNodeData } from "@/types/workflow";

export function AgentNode({ data }: NodeProps<Node<AgentNodeData, "agent">>) {
  return (
    <div className="rounded-lg border-2 border-indigo-600 bg-white px-4 py-3 min-w-[200px] shadow">
      <div className="font-semibold text-indigo-900">{data.role_name || "Agent"}</div>
      <div className="text-xs text-gray-500 mt-1">{data.provider || "openai"} / {data.model || "default"}</div>
      {data.tools?.length ? (
        <div className="text-xs text-gray-600 mt-1">Tools: {data.tools.join(", ")}</div>
      ) : null}
    </div>
  );
}
