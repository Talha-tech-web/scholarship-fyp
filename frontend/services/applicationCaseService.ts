import type {
  ApplicationTask,
  ScholarshipApplicationCase,
  VerificationResult,
} from "@/types";
import { ApiError, apiRequest } from "./apiClient";

/**
 * Service contract for ScholarshipApplicationCase backend API integration.
 */
export interface ApplicationCaseServiceContract {
  listCases(): Promise<ScholarshipApplicationCase[]>;
  getCaseById(caseId: string): Promise<ScholarshipApplicationCase | null>;
  listTasks(caseId: string): Promise<ApplicationTask[]>;
  getVerificationResult(caseId: string): Promise<VerificationResult | null>;
}

export const applicationCaseService: ApplicationCaseServiceContract & {
  createCase(
    studentId: string,
    scholarshipId: string
  ): Promise<ScholarshipApplicationCase>;
  generateTasks(caseId: string): Promise<{
    case_id: string;
    tasks: ApplicationTask[];
    summary: string;
  }>;
} = {
  async listCases(): Promise<ScholarshipApplicationCase[]> {
    return apiRequest<ScholarshipApplicationCase[]>("/api/v1/cases", {
      method: "GET",
    });
  },

  async getCaseById(
    caseId: string
  ): Promise<ScholarshipApplicationCase | null> {
    try {
      return await apiRequest<ScholarshipApplicationCase>(
        `/api/v1/cases/${encodeURIComponent(caseId)}`,
        { method: "GET" }
      );
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        return null;
      }
      throw error;
    }
  },

  async createCase(
    studentId: string,
    scholarshipId: string
  ): Promise<ScholarshipApplicationCase> {
    return apiRequest<ScholarshipApplicationCase>("/api/v1/cases", {
      method: "POST",
      body: JSON.stringify({
        student_id: studentId,
        scholarship_id: scholarshipId,
      }),
    });
  },

  async listTasks(caseId: string): Promise<ApplicationTask[]> {
    return apiRequest<ApplicationTask[]>(
      `/api/v1/cases/${encodeURIComponent(caseId)}/tasks`,
      { method: "GET" }
    );
  },

  async generateTasks(caseId: string) {
    return apiRequest<{
      case_id: string;
      tasks: ApplicationTask[];
      summary: string;
    }>(`/api/v1/cases/${encodeURIComponent(caseId)}/tasks/generate`, {
      method: "POST",
    });
  },

  async getVerificationResult(_caseId: string): Promise<VerificationResult | null> {
    // VerificationAgent endpoint is reserved for a later milestone.
    return null;
  },
};
