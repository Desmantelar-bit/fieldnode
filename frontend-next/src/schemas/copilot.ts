import { z } from 'zod';

export const CopilotResponseSchema = z.object({
  status: z.enum(['ANSWERED', 'REFUSED']),
  answer: z.string(),
  provider: z.string(),
  sources: z.array(z.object({
    source_id: z.string(),
    kind: z.string(),
    title: z.string(),
    text: z.string(),
    version: z.string().optional(),
  })),
});
