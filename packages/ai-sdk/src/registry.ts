import type { AICompletionRequest, AICompletionResponse, AIProviderId } from '@techaura/types';
import { type AIProviderAdapter, MockAIProviderAdapter } from './provider';

export class AIProviderRegistry {
  private readonly adapters = new Map<AIProviderId, AIProviderAdapter>();
  private defaultProviderId: AIProviderId;

  constructor(defaultProviderId: AIProviderId = 'mock') {
    this.defaultProviderId = defaultProviderId;
    this.register(new MockAIProviderAdapter());
  }

  register(adapter: AIProviderAdapter): void {
    this.adapters.set(adapter.id, adapter);
  }

  setDefault(providerId: AIProviderId): void {
    if (!this.adapters.has(providerId)) {
      throw new Error(`AI provider "${providerId}" is not registered.`);
    }
    this.defaultProviderId = providerId;
  }

  get(providerId?: AIProviderId): AIProviderAdapter {
    const targetId = providerId ?? this.defaultProviderId;
    const adapter = this.adapters.get(targetId);
    if (!adapter) {
      throw new Error(`AI provider "${targetId}" is not registered.`);
    }
    return adapter;
  }

  listProviders(): AIProviderId[] {
    return Array.from(this.adapters.keys());
  }

  complete(request: AICompletionRequest): Promise<AICompletionResponse> {
    return this.get(request.provider).complete(request);
  }
}
