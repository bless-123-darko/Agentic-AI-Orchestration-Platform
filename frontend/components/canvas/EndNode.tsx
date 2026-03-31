import type { Node, NodeProps } from "@xyflow/react";

export type EndNodeData = Record<string, never>;

export function EndNode(_props: NodeProps<Node<EndNodeData, "end">>) {
  return (
    <div className="rounded-lg border-2 border-red-600 bg-red-50 px-4 py-2 min-w-[120px] text-center font-medium text-red-800">
      End
    </div>
  );
}
