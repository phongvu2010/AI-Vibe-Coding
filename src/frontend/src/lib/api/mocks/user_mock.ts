import { User } from '../../../types/user';
import type { PaginatedResponse, ApiResponseWrapper } from '../client';

/**
 * Wave 1 Mock Fixtures tự động sinh từ OpenAPI đặc tả (UserResponse).
 * Đồng bộ chuẩn hóa 100% snake_case và RFC 4122 UUID.
 */
export const mockUsers: User[] = [
  {
    "email": "alex.techlead@vibe.dev",
    "full_name": "Alex Tech Lead",
    "is_active": true,
    "id": "824b4bb0-91a2-49d7-8059-9256ea6cecc7",
    "created_at": "2026-11-30T11:12:50Z",
    "updated_at": "2026-11-30T11:12:50Z"
},
  {
    "email": "sarah.qa@vibe.dev",
    "full_name": "Sarah QA Lead",
    "is_active": true,
    "id": "d35e3f3f-34c1-4847-af09-9b6acfef8316",
    "created_at": "2026-11-30T11:12:50Z",
    "updated_at": "2026-11-30T11:12:50Z"
},
];

/**
 * Wave 1 Mock Fixture: Chuẩn HTTP Paginated Response Envelope
 */
export const mockPaginatedUsers: PaginatedResponse<User> = {
  items: mockUsers,
  total: mockUsers.length,
  skip: 0,
  limit: 100,
};

/**
 * Wave 1 Mock Fixture: Chuẩn HTTP Data Envelope Wrapper
 */
export const mockWrappedUsers: ApiResponseWrapper<User[]> = {
  data: mockUsers,
  status: 200,
  message: "Users retrieved successfully",
  success: true,
};
