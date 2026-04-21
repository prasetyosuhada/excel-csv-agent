import type { ChatResponse, HealthResponse, SessionSnapshot } from "./types";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Unexpected server error" }));
    throw new Error(payload.detail ?? "Unexpected server error");
  }
  return response.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  return parseResponse<HealthResponse>(response);
}

export async function uploadSession(file: File): Promise<SessionSnapshot> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/sessions`, {
    method: "POST",
    body: formData,
  });
  return parseResponse<SessionSnapshot>(response);
}

export async function fetchSession(sessionId: string): Promise<SessionSnapshot> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}`);
  return parseResponse<SessionSnapshot>(response);
}

export async function sendChat(sessionId: string, message: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message }),
  });
  return parseResponse<ChatResponse>(response);
}

export async function deleteSession(sessionId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Failed to delete session" }));
    throw new Error(payload.detail ?? "Failed to delete session");
  }
}
