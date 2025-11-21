// User types
export interface User {
  id: string;
  email: string;
  name: string;
  avatar?: string;
  preferences: UserPreferences;
  createdAt: string;
}

export interface UserPreferences {
  defaultLanguage: string;
  theme: 'light' | 'dark';
  translationSettings: TranslationSettings;
}

export interface TranslationSettings {
  targetLanguage: string;
  autoTranslate: boolean;
  preserveFormatting: boolean;
}

// Document types
export interface Document {
  id: string;
  name: string;
  type: 'pdf' | 'docx' | 'image' | 'text';
  size: number;
  status: 'uploading' | 'processing' | 'processed' | 'completed' | 'failed';
  uploadedAt: string;
  processedAt?: string;
  languages: string[];
  extractedText?: string;
  entities?: Entity[];
  translations?: Translation[];
  metadata?: DocumentMetadata;
}

export interface DocumentMetadata {
  pageCount?: number;
  wordCount?: number;
  detectedLanguages: string[];
  confidence: number;
}

export interface Entity {
  id: string;
  text: string;
  type: 'person' | 'organization' | 'location' | 'date' | 'money' | 'other';
  confidence: number;
  position: {
    start: number;
    end: number;
  };
}

export interface Translation {
  language: string;
  text: string;
  confidence: number;
}

// Search types
export interface SearchQuery {
  query: string;
  language?: string;
  filters?: SearchFilters;
}

export interface SearchFilters {
  documentType?: string[];
  dateRange?: {
    start: string;
    end: string;
  };
  languages?: string[];
}

export interface SearchResult {
  documentId: string;
  documentName: string;
  snippet: string;
  relevance: number;
  language: string;
  entities: Entity[];
}

// API Response types
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
  confirmPassword: string;
}

export interface UploadResponse {
  documentId: string;
  status: string;
  message: string;
}

// UI types
export interface NavItem {
  label: string;
  path: string;
  icon: string;
  requiresAuth?: boolean;
}

export interface Breadcrumb {
  label: string;
  path?: string;
  active?: boolean;
}
