export type UploadResponse = {
  success: boolean;
  document_id: string;
  filename: string;
};

export type AskResponse = {
  answer: string;
};

export type DocumentListItem = {
  id: string;
  filename: string;
  upload_time: string;
};

export type ChatListItem = {
  id: string;
  question: string;
  answer: string;
  created_at: string;
};

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail ?? "Request failed");
  }

  return response.json() as Promise<T>;
}

export async function uploadPdf(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${apiBaseUrl}/upload`, {
    method: "POST",
    body: formData,
  });

  return parseResponse<UploadResponse>(response);
}

export async function askQuestion(question: string): Promise<AskResponse> {
  const response = await fetch(`${apiBaseUrl}/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  return parseResponse<AskResponse>(response);
}

export async function fetchDocuments(): Promise<DocumentListItem[]> {
  const response = await fetch(`${apiBaseUrl}/documents`);
  return parseResponse<DocumentListItem[]>(response);
}

export async function fetchChats(): Promise<ChatListItem[]> {
  const response = await fetch(`${apiBaseUrl}/chats`);
  return parseResponse<ChatListItem[]>(response);
}
