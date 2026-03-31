import type { Node, Edge } from "@xyflow/react";

export type AgentNodeData = {
  role_name: string;
  system_prompt: string;
  provider: string;
  model: string;
  temperature: number;
  max_tokens: number;
  max_retries: number;
  timeout_seconds: number;
  tools: string[];
  output_schema: string;
};

export type ToolNodeData = { tool_name: string };
export type CheckpointNodeData = { label: string; timeout_hours: number };

export type WorkflowNode = Node<
  AgentNodeData | ToolNodeData | CheckpointNodeData | Record<string, never>,
  "start" | "end" | "agent" | "tool" | "checkpoint"
>;
export type WorkflowEdge = Edge;

export interface WorkflowDefinition {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  viewport?: { x: number; y: number; zoom: number };
}
