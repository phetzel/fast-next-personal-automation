/**
 * OpenClaw integration types.
 */

import type { JSONSchema } from "./pipeline";

export interface OpenClawToken {
  id: string;
  provider: string;
  name: string;
  scopes: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
  last_used_at: string | null;
  expires_at: string | null;
}

export interface OpenClawTokenListResponse {
  items: OpenClawToken[];
  total: number;
}

export interface OpenClawTokenCreateRequest {
  name: string;
  scopes?: string[];
  expires_at?: string | null;
}

export interface OpenClawTokenCreateResponse {
  token: string;
  token_info: OpenClawToken;
}

export interface AgentTaskTypeInfo {
  task_type: string;
  description: string;
  area: string | null;
  tags: string[];
  required_scope: string;
  allowed_providers: string[];
  schedule_input_schema: JSONSchema;
  payload_schema: JSONSchema;
  result_schema: JSONSchema;
}

export interface AgentTaskTypeListResponse {
  task_types: AgentTaskTypeInfo[];
  total: number;
}
