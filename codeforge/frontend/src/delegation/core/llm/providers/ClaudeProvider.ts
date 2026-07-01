import { LLMMessage, LLMProvider, LLMResponse, LLMToolDefinition } from '../types';

const API_URL = typeof import.meta !== 'undefined' && (import.meta as any).env?.VITE_API_URL
  ? (import.meta as any).env.VITE_API_URL
  : 'http://localhost:8000';

export class ClaudeProvider implements LLMProvider {
  async generateCompletion(
    messages: LLMMessage[],
    _tools?: LLMToolDefinition[],
    systemInstruction?: string,
    _modelName?: string
  ): Promise<LLMResponse> {
    const history = messages
      .filter(m => m.content)
      .map(m => `${m.role}: ${m.content}`)
      .join('\n');

    try {
      const res = await fetch(`${API_URL}/api/llm/complete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: history,
          system: systemInstruction || 'You are a helpful AI agent in a software development team.',
        }),
      });
      const data = await res.json();
      return { content: data.content || null };
    } catch (e) {
      console.error('ClaudeProvider error:', e);
      return { content: 'I am processing...' };
    }
  }
}
