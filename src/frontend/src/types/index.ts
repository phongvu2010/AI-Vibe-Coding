// Universal TypeScript Definitions for AI-Vibe-Coding (Day-0 Clean Skeleton)
export interface BaseEntity {
  id: string;
  created_at: string;
  updated_at: string;
}

export interface ApiErrorResponse {
  detail: string;
  code?: string;
  status_code?: number;
}
