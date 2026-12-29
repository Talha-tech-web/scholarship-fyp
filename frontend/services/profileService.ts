import type { ProfileInput, StudentProfile } from "@/types";
import { ApiError, apiRequest } from "./apiClient";

/**
 * Service contract for Student Profile backend API integration.
 */
export interface ProfileServiceContract {
  getProfile(studentId?: string): Promise<StudentProfile | null>;
  saveProfile(
    profile: Partial<ProfileInput> | Partial<StudentProfile>
  ): Promise<StudentProfile>;
}

export const profileService: ProfileServiceContract = {
  async getProfile(studentId?: string): Promise<StudentProfile | null> {
    const path = studentId
      ? `/api/v1/profiles/${encodeURIComponent(studentId)}`
      : "/api/v1/profiles";
    try {
      return await apiRequest<StudentProfile>(path, { method: "GET" });
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        return null;
      }
      throw error;
    }
  },

  async saveProfile(
    profile: Partial<ProfileInput> | Partial<StudentProfile>
  ): Promise<StudentProfile> {
    return apiRequest<StudentProfile>("/api/v1/profiles", {
      method: "POST",
      body: JSON.stringify(profile),
    });
  },
};
