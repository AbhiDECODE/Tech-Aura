export type AIProviderId = 'openai' | 'anthropic' | 'gemini' | 'mock';

export type AIMessageRole = 'system' | 'user' | 'assistant' | 'tool';

export interface AIMessage {
  role: AIMessageRole;
  content: string;
  name?: string;
}

export interface AICompletionRequest {
  tenantId: string;
  provider?: AIProviderId;
  model?: string;
  messages: AIMessage[];
  temperature?: number;
  maxTokens?: number;
  correlationId?: string;
}

export interface AIUsageMetrics {
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
}

export interface AICompletionResponse {
  provider: AIProviderId;
  model: string;
  content: string;
  usage: AIUsageMetrics;
  latencyMs: number;
}
