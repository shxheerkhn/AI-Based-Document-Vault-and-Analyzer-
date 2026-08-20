// Shared types mirroring the FastAPI `documents` table / responses.

export interface VaultDocument {
  id: string;
  filename: string;
  storage_path: string;
  file_type: string;
  file_size: number;
  title: string | null;
  summary: string | null;
  category: string | null;
  keywords: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface ApiErrorBody {
  detail?: string;
}
