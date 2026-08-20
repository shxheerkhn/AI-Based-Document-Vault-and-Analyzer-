
const STORAGE_KEY = "vault.apiBase";

const DEFAULT_BASE =
    window.location.hostname === "127.0.0.1" ||
    window.location.hostname === "localhost"
        ? "http://127.0.0.1:8000"
        : window.location.origin;
export class ApiError extends Error {
    constructor(message, status) {
        super(message);
        this.status = status;
    }
}
export function getApiBase() {
    return window.localStorage.getItem(STORAGE_KEY) || DEFAULT_BASE;
}
export function setApiBase(value) {
    window.localStorage.setItem(STORAGE_KEY, value.replace(/\/+$/, ""));
}
async function parseError(response) {
    let message = `Request failed with status ${response.status}`;
    try {
        const body = (await response.json());
        if (body.detail) {
            message = body.detail;
        }
    }
    catch {
        // Response body was not JSON; keep the default message.
    }
    throw new ApiError(message, response.status);
}
export async function checkHealth() {
    try {
        const response = await fetch(`${getApiBase()}/health`);
        return response.ok;
    }
    catch {
        return false;
    }
}
export async function listDocuments() {
    const response = await fetch(`${getApiBase()}/documents`);
    if (!response.ok)
        return parseError(response);
    return response.json();
}
export async function getDocument(id) {
    const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`);
    if (!response.ok)
        return parseError(response);
    return response.json();
}
export async function uploadDocument(file) {
    const form = new FormData();
    form.append("file", file);
    const response = await fetch(`${getApiBase()}/documents/upload`, {
        method: "POST",
        body: form,
    });
    if (!response.ok)
        return parseError(response);
    return response.json();
}
export async function updateDocument(id, file) {
    const form = new FormData();
    form.append("file", file);
    const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`, {
        method: "PUT",
        body: form,
    });
    if (!response.ok)
        return parseError(response);
    return response.json();
}
export async function deleteDocument(id) {
    const response = await fetch(`${getApiBase()}/documents/${encodeURIComponent(id)}`, {
        method: "DELETE",
    });
    if (!response.ok)
        return parseError(response);
}
export function downloadUrl(id) {
    return `${getApiBase()}/documents/${encodeURIComponent(id)}/download`;
}
