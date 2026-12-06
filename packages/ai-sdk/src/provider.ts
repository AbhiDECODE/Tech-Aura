import type { AICompletionRequest, AICompletionResponse, AIProviderId } from '@techaura/types';

export interface AIProviderAdapter {
  readonly id: AIProviderId;
  readonly defaultModel: string;
  complete(request: AICompletionRequest): Promise<AICompletionResponse>;
}

/**
 * Deterministic mock adapter used in local development and CI when external
 * provider keys are not configured.
 */
export class MockAIProviderAdapter implements AIProviderAdapter {
  readonly id: AIProviderId = 'mock';
  readonly defaultModel = 'techaura-mock-v1';

  complete(request: AICompletionRequest): Promise<AICompletionResponse> {
    const lastUserMessage = [...request.messages].reverse().find((m) => m.role === 'user');
    const promptPreview = lastUserMessage?.content.slice(0, 120) ?? 'empty';

    return Promise.resolve({
      provider: this.id,
      model: request.model ?? this.defaultModel,
      content: `[mock-ai:${request.tenantId}] Processed prompt: ${promptPreview}`,
      usage: {
        promptTokens: 16,
        completionTokens: 12,
        totalTokens: 28,
      },
      latencyMs: 1,
    });
  }
}
