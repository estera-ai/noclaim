/** One chat-completions request, OpenAI format. */
export interface CompletionRequest {
  model?: string;
  messages: Array<Record<string, unknown>>;
  tools?: Array<Record<string, unknown>>;
  tool_choice?: unknown;
  temperature?: number;
  max_tokens?: number;
  [param: string]: unknown;
}

/** The part of a chat-completions response that noclaim reads. */
export interface CompletionResponse {
  choices: Array<{
    finish_reason?: string | null;
    message: {
      content?: string | null | Array<{ type?: string; text?: string }>;
      tool_calls?: Array<{ id: string; function: { name: string; arguments: string } }>;
    };
  }>;
}

export interface Action<Context = unknown> {
  /** Name of the tool that performs the action. */
  tool: string;
  /** What a reply would be telling the customer, e.g. "the report was registered or sent to the team". */
  claim: string;
  /** Return false to skip this action for the current turn. Runs on every check. */
  when?: (context: Context) => boolean;
  /** Message used to force the call. Defaults to a generic one built from `claim`. */
  nudge?: string;
}

export interface GuardOptions<Context = unknown> {
  /** Sends one request to any OpenAI-compatible chat-completions endpoint. */
  complete: (request: CompletionRequest) => Promise<CompletionResponse>;
  /** The agent's model, used for the forced call. */
  model?: string;
  /** Model for the yes/no check. Defaults to `model`. */
  classifierModel?: string;
  actions: Array<Action<Context>>;
  /** Extra lines for the classifier: replies in your product that look like a claim and are not. */
  notAClaim?: string[] | ((context: Context | undefined) => string[]);
  /** Remove fixed wording from the reply before it is checked. The reply itself is not changed. */
  strip?: (reply: string) => string;
  /** Output cap for the check. Keep it roomy for models that think before answering. Default 1000. */
  classifierMaxTokens?: number;
  /** Output cap for the forced call. Default 512. */
  forceMaxTokens?: number;
  /**
   * Extra request fields for the check, merged over the default `max_tokens`.
   * Set it to `undefined` to drop it, for models that reject it.
   */
  classifierRequest?: Record<string, unknown>;
  /**
   * Extra request fields for the forced call, merged over the defaults (`max_tokens`, `tool_choice`).
   * `{ tool_choice: "auto" }` is for models that refuse a forced tool.
   */
  forceRequest?: Record<string, unknown>;
}

export interface Detection {
  /** Tools the reply claims without a call this turn. */
  claimed: string[];
  /** The classifier's answer was cut off or unreadable; nothing is claimed in that case. */
  unclear: boolean;
  raw: string | null;
}

export interface ForcedCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  /** The assistant message holding the call, to append before the tool result. */
  message: Record<string, unknown>;
}

export interface CheckResult {
  /** ok: nothing claimed. forced: `toolCall` is ready to run. unforced: claimed, but there is no valid call to run. */
  status: "ok" | "forced" | "unforced";
  claimed: string[];
  unclear: boolean;
  toolCall: ForcedCall | null;
}

export interface Guard<Context = unknown> {
  detect(input: { reply: string; lastUserMessage?: string; calledTools?: string[]; context?: Context }): Promise<Detection>;
  force(input: { messages: Array<Record<string, unknown>>; reply: string; tool: string; tools: Array<Record<string, unknown>> }): Promise<ForcedCall | null>;
  check(input: {
    messages: Array<Record<string, unknown>>;
    reply: string;
    tools: Array<Record<string, unknown>>;
    calledTools?: string[];
    lastUserMessage?: string;
    context?: Context;
  }): Promise<CheckResult>;
}

export function createGuard<Context = unknown>(options: GuardOptions<Context>): Guard<Context>;
