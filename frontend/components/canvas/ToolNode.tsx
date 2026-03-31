import type { Node, NodeProps } from "@xyflow/react";
import type { ToolNodeData } from "@/types/workflow";

export function ToolNode({ data }: NodeProps<Node<ToolNodeData, "tool">>) {
  return (
    <div className="rounded-lg border-2 border-amber-600 bg-amber-50 px-4 py-2 min-w-[140px] text-center font-medium text-amber-800">
      Tool: {data.tool_name || "Tool"}
    </div>
  );
}
