import apiService from './api';

export interface BackendDocument {
  id: number;
  owner: number;
  name: string;
  size: number;
  type: string;
  status: 'uploaded' | 'processing' | 'processed' | 'failed';
  languages: any[];
  file: string; // URL
  text_content?: string;
  translated_text?: string;
  summary?: string;
  text_confidence?: number;
  created_at: string;
  updated_at: string;
}

class DocumentService {
  async list(): Promise<BackendDocument[]> {
    const data = await apiService.get<BackendDocument[]>('/documents/');
    return Array.isArray(data) ? data : [];
  }

  async upload(file: File): Promise<BackendDocument> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/documents/`, {
      method: 'POST',
      headers: {
        ...(apiService.getToken() ? { Authorization: `Token ${apiService.getToken()}` } : {}),
      },
      body: formData,
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({} as any));
      throw new Error(err.error || err.message || `Upload failed (${response.status})`);
    }
    return response.json();
  }

  async detail(id: number): Promise<BackendDocument> {
    return apiService.get<BackendDocument>(`/documents/${id}/`);
  }

  async ocr(id: number): Promise<BackendDocument> {
    return apiService.post<BackendDocument>(`/documents/${id}/ocr/`, {});
  }

  async process(id: number): Promise<BackendDocument> {
    return apiService.post<BackendDocument>(`/documents/${id}/process/`, {});
  }

  async translate(id: number, targetLang: string): Promise<BackendDocument> {
    return apiService.post<BackendDocument>(
      `/documents/${id}/translate/`,
      {},
      { target_lang: targetLang }
    );
  }

  async search(q: string): Promise<BackendDocument[]> {
    const res = await apiService.get<{ results: BackendDocument[] }>(`/documents/search/?q=${encodeURIComponent(q)}`);
    return res.results || [];
  }
}

export const documentService = new DocumentService();
export default documentService;
