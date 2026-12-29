import type { EligibilityResult, Scholarship, StudentProfile } from "@/types";
import { ApiError, apiRequest } from "./apiClient";

export interface ScholarshipDiscoveryResult {
  scholarships: Scholarship[];
  matched_count: number;
  notes: string[];
}

/**
 * Service contract for Scholarship & Eligibility backend API integration.
 */
export interface ScholarshipServiceContract {
  listScholarships(): Promise<Scholarship[]>;
  getScholarshipById(scholarshipId: string): Promise<Scholarship | null>;
  getEligibilityResult(
    scholarshipId: string,
    studentId?: string
  ): Promise<EligibilityResult | null>;
}

export const scholarshipService: ScholarshipServiceContract & {
  discoverScholarships(params: {
    student_id?: string;
    student_profile?: StudentProfile;
    query?: string;
    target_field?: string;
  }): Promise<ScholarshipDiscoveryResult>;
} = {
  async listScholarships(): Promise<Scholarship[]> {
    return apiRequest<Scholarship[]>("/api/v1/scholarships", { method: "GET" });
  },

  async getScholarshipById(scholarshipId: string): Promise<Scholarship | null> {
    try {
      return await apiRequest<Scholarship>(
        `/api/v1/scholarships/${encodeURIComponent(scholarshipId)}`,
        { method: "GET" }
      );
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        return null;
      }
      throw error;
    }
  },

  async getEligibilityResult(
    scholarshipId: string,
    studentId?: string
  ): Promise<EligibilityResult | null> {
    const query = studentId
      ? `?student_id=${encodeURIComponent(studentId)}`
      : "";
    try {
      return await apiRequest<EligibilityResult>(
        `/api/v1/eligibility/${encodeURIComponent(scholarshipId)}${query}`,
        { method: "GET" }
      );
    } catch (error) {
      if (
        error instanceof ApiError &&
        (error.status === 400 || error.status === 404)
      ) {
        return null;
      }
      throw error;
    }
  },

  async discoverScholarships(params): Promise<ScholarshipDiscoveryResult> {
    return apiRequest<ScholarshipDiscoveryResult>(
      "/api/v1/scholarships/discover",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    );
  },
};
