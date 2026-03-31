import type { Node, NodeProps } from "@xyflow/react";

export type StartNodeData = Record<string, never>;

export function StartNode(_props: NodeProps<Node<StartNodeData, "start">>) {
  return (
    <div className="rounded-lg border-2 border-green-600 bg-green-50 px-4 py-2 min-w-[120px] text-center font-medium text-green-800">
      Start
    </div>
  );
}
