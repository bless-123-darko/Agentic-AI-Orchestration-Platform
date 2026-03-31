import type { Node, NodeProps } from "@xyflow/react";
import type { CheckpointNodeData } from "@/types/workflow";

export function CheckpointNode({ data }: NodeProps<Node<CheckpointNodeData, "checkpoint">>) {
  return (
    <div className="rounded-lg border-2 border-purple-600 bg-purple-50 px-4 py-2 min-w-[140px] text-center font-medium text-purple-800">
      Checkpoint: {data.label || "Approval"}
    </div>
  );
}
