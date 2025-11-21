// ✅ frontend/src/services/api.ts

const API_BASE_URL =
	(typeof import.meta !== 'undefined' && (import.meta as any)?.env?.VITE_API_URL) ||
	process.env.REACT_APP_API_URL ||
	"http://localhost:8000/api";

class ApiService {
	private baseURL: string;
	private token: string | null;

	constructor(baseURL: string) {
		this.baseURL = baseURL;
		this.token = localStorage.getItem("auth_token");
	}

	// ✅ Always return raw JSON (no wrappers)
	private async request<T>(
		method: string,
		path: string,
		body?: any,
		params?: Record<string, any>
	): Promise<T> {
		let url = new URL(this.baseURL + path);
		if (params) {
			Object.entries(params).forEach(([k, v]) =>
				url.searchParams.append(k, String(v))
			);
		}

		const res = await fetch(url.toString(), {
			method,
			headers: {
				"Content-Type": "application/json",
				...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
			},
			body: body ? JSON.stringify(body) : undefined,
			credentials: "include",
		});

		const data = await res.json().catch(() => ({}));
		if (!res.ok) {
			const err =
				data?.error ||
				data?.detail ||
				data?.message ||
				`Request failed (${res.status})`;
			throw new Error(err);
		}
		return data as T;
	}

	get<T>(path: string, params?: Record<string, any>) {
		return this.request<T>("GET", path, undefined, params);
	}

	post<T>(path: string, body?: any, params?: Record<string, any>) {
		return this.request<T>("POST", path, body, params);
	}

	put<T>(path: string, body?: any) {
		return this.request<T>("PUT", path, body);
	}

	delete<T>(path: string) {
		return this.request<T>("DELETE", path);
	}

	setToken(token: string | null) {
		this.token = token;
		token
			? localStorage.setItem("auth_token", token)
			: localStorage.removeItem("auth_token");
	}

	getToken() {
		return this.token;
	}
}

export const apiService = new ApiService(API_BASE_URL);
export default apiService;
