import { z } from "zod";

export const nodeTypeSchema = z.enum([
  "trigger",
  "llm_agent",
  "knowledge_retrieval",
  "tool_call",
  "condition",
  "transform",
  "approval",
  "output",
]);

export const graphNodeSchema = z.object({
  id: z.string(),
  type: nodeTypeSchema,
  name: z.string(),
  position: z.object({ x: z.number(), y: z.number() }),
  data: z.record(z.unknown()).default({}),
});

export const graphEdgeSchema = z.object({
  id: z.string(),
  source: z.string(),
  target: z.string(),
  source_handle: z.string().nullable().optional(),
  label: z.string().nullable().optional(),
});

export const workflowGraphSchema = z.object({
  nodes: z.array(graphNodeSchema),
  edges: z.array(graphEdgeSchema),
  knowledge_base_id: z.string().nullable().optional(),
  model_config_default: z.record(z.unknown()).optional(),
});

export type WorkflowGraph = z.infer<typeof workflowGraphSchema>;
