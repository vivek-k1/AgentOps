import { describe, expect, it } from "vitest";
import { z } from "zod";

const nodeTypeSchema = z.enum([
  "trigger",
  "llm_agent",
  "knowledge_retrieval",
  "tool_call",
  "condition",
  "transform",
  "approval",
  "output",
]);

describe("workflow graph schema", () => {
  it("accepts a minimal graph", () => {
    const node = z.object({
      id: z.string(),
      type: nodeTypeSchema,
      name: z.string(),
      position: z.object({ x: z.number(), y: z.number() }),
    });
    const parsed = z.object({ nodes: z.array(node) }).parse({
      nodes: [
        { id: "t", type: "trigger", name: "t", position: { x: 0, y: 0 } },
        { id: "o", type: "output", name: "o", position: { x: 1, y: 1 } },
      ],
    });
    expect(parsed.nodes).toHaveLength(2);
  });
});
