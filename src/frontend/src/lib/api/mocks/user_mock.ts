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
    "id": "ab4688e1-374f-415a-a5cf-53a3b99246b4",
    "created_at": "2026-11-30T14:03:59Z",
    "updated_at": "2026-11-30T14:03:59Z"
},
  {
    "email": "sarah.qa@vibe.dev",
    "full_name": "Sarah QA Lead",
    "is_active": true,
    "id": "561f32d9-e536-49e0-a219-0a92f0f33432",
    "created_at": "2026-11-30T14:03:59Z",
    "updated_at": "2026-11-30T14:03:59Z"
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
