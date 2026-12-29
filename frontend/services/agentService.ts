import type { SourceEvidence } from "@/types";
import { apiRequest } from "./apiClient";

export interface AgentStatusResponse {
  online: boolean;
  agent_name: string;
  active_agents: string[];
  scholarship_count: number;
  has_student_profile: boolean;
  active_case_count: number;
  message: string;
}

export interface AgentChatRequest {
  message: string;
  student_id?: string | null;
  scholarship_id?: string | null;
  case_id?: string | null;
  current_route?: string | null;
}

export interface AgentChatResponse {
  agent_used: string;
  reply: string;
  citations: SourceEvidence[];
  suggested_actions: string[];
  context_summary: Record<string, unknown>;
}

export const agentService = {
  async getStatus(): Promise<AgentStatusResponse> {
    return apiRequest<AgentStatusResponse>("/api/v1/agent/status", {
      method: "GET",
    });
  },

  async chat(payload: AgentChatRequest): Promise<AgentChatResponse> {
    return apiRequest<AgentChatResponse>("/api/v1/agent/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
