// Stubbed — replaced by ClaudeProvider. Kept to avoid breaking any residual imports.
import { LLMMessage, LLMProvider, LLMResponse, LLMToolDefinition } from '../types';
import { ClaudeProvider } from './ClaudeProvider';

export class GeminiProvider implements LLMProvider {
  constructor(_apiKey: string) {}

  async generateCompletion(
    messages: LLMMessage[],
    tools?: LLMToolDefinition[],
    systemInstruction?: string,
    modelName?: string
  ): Promise<LLMResponse> {
    return new ClaudeProvider().generateCompletion(messages, tools, systemInstruction, modelName);
  }
}
