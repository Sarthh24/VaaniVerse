import apiService from './api';
import { LoginRequest, RegisterRequest } from '../types';

export interface ProfileResponse {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  avatar?: string;
  bio?: string;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  default_language: string;
  theme_preference: 'light' | 'dark';
  auto_translate: boolean;
  target_language: string;
  profile?: any;
}

export interface LoginResponse {
  message: string;
  user: ProfileResponse;
  token: string;
}

export interface RegisterResponse {
  message: string;
  user: ProfileResponse;
  token: string;
}

class AuthService {
  async register(data: RegisterRequest): Promise<RegisterResponse> {
    const response = await apiService.post<RegisterResponse>('/auth/register/', {
      email: data.email,
      username: data.email, // Use email as username for now
      first_name: data.name.split(' ')[0] || '',
      last_name: data.name.split(' ').slice(1).join(' ') || '',
      password: data.password,
      password_confirm: data.confirmPassword,
    });

    // Set token for future requests
    apiService.setToken(response.token);
    return response;
  }

  async login(email: string, password: string): Promise<LoginResponse> {
    const response = await apiService.post<LoginResponse>('/auth/login/', {
      email,
      password,
    });

    // Set token for future requests
    apiService.setToken(response.token);
    return response;
  }

  async logout(): Promise<void> {
    try {
      await apiService.post('/auth/logout/', {});
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      // Clear token regardless of API response
      apiService.setToken(null);
    }
  }

  async getProfile(): Promise<ProfileResponse> {
    return apiService.get<ProfileResponse>('/auth/profile/');
  }

  async updateProfile(data: Partial<ProfileResponse>): Promise<ProfileResponse> {
    return apiService.put<ProfileResponse>('/auth/profile/update/', data);
  }

  async changePassword(oldPassword: string, newPassword: string): Promise<{ message: string }> {
    return apiService.post<{ message: string }>('/auth/change-password/', {
      old_password: oldPassword,
      new_password: newPassword,
      new_password_confirm: newPassword,
    });
  }

  async forgotPassword(email: string): Promise<{ message: string }> {
    return apiService.post<{ message: string }>('/auth/forgot-password/', {
      email,
    });
  }

  async resetPassword(uid: string, token: string, newPassword: string): Promise<{ message: string }> {
    return apiService.post<{ message: string }>('/auth/reset-password/', {
      uid,
      token,
      new_password: newPassword,
    });
  }

  // Helper method to convert Django user to our User type used in UI
  convertToUser(djangoUser: ProfileResponse) {
    return {
      id: djangoUser.id.toString(),
      email: djangoUser.email,
      name: djangoUser.full_name || `${djangoUser.first_name} ${djangoUser.last_name}`.trim(),
      avatar: djangoUser.avatar,
      preferences: {
        defaultLanguage: djangoUser.default_language,
        theme: djangoUser.theme_preference,
        translationSettings: {
          targetLanguage: djangoUser.target_language,
          autoTranslate: djangoUser.auto_translate,
          preserveFormatting: true,
        },
      },
      createdAt: djangoUser.created_at,
    };
  }
}

export const authService = new AuthService();
export default authService;
