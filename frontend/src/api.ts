import type { VaultDocument, ApiErrorBody } from "./types.js";

const STORAGE_KEY = "vault.apiBase";
const DEFAULT_BASE =
  window.location.hostname === "127.0.0.1" ||
  window.location.hostname === "localhost"
    ? "http://127.0.0.1:8000"
    : window.location.origin;

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getApiBase(): string {
  return window.localStorage.getItem(STORAGE_KEY) || DEFAULT_BASE;
}

export function setApiBase(value: string): void {
  window.localStorage.setItem(STORAGE_KEY, value.replace(/\/+$/, ""));
}

async function parseError(response: Response): Promise<never> {
  let message = `Request failed with status ${response.status}`;
  try {
    const body = (await response.json()) as ApiErrorBody;
    if (body.detail) {
      message = body.detail;
    }
  } catch {
    // Response body was not JSON; keep the default message.
  }
  throw new ApiError(message, response.status);
}

export async function checkHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${getApiBase()}/health`);
    return response.ok;
  } catch {
    return false;
  }
}

export async function listDocuments(): Promise<VaultDocument[]> {
  const response = await fetch(`${getApiBase()}/documents`);
  if (!response.ok) return parseError(response);
  return response.json();
}

export async function getDocument(id: string): Promise<VaultDocument> {
  const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`);
  if (!response.ok) return parseError(response);
  return response.json();
}

export async function uploadDocument(file: File): Promise<VaultDocument> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${getApiBase()}/documents/upload`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) return parseError(response);
  return response.json();
}

export async function updateDocument(id: string, file: File): Promise<VaultDocument> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`, {
    method: "PUT",
    body: form,
  });
  if (!response.ok) return parseError(response);
  return response.json();
}

export async function deleteDocument(id: string): Promise<void> {
  const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (!response.ok) return parseError(response);
}

export function downloadUrl(id: string): string {
  return `${getApiBase()}/documents/${encodeURIComponent(id)}/download`;
}
