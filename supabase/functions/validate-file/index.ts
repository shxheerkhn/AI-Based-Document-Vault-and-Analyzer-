// supabase/functions/validate-file/index.ts
//
// Validates uploaded file metadata (filename, MIME type, size) BEFORE
// the file is uploaded to Supabase Storage. Runs on Deno.
//
// Expected input (JSON body):
//   { "filename": "report.pdf", "file_type": "application/pdf", "file_size": 2450000 }
//
// Response:
//   200 { "valid": true,  "message": "File accepted" }
//   400 { "valid": false, "message": "<reason>" }

const ALLOWED_MIME_TYPES = ["application/pdf", "text/plain"];
const MAX_FILE_SIZE = 10485760; // 10 MB

interface ValidateFileRequest {
  filename?: string;
  file_type?: string;
  file_size?: number;
}

function jsonResponse(body: Record<string, unknown>, status: number): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") {
    return jsonResponse({ valid: false, message: "Method not allowed" }, 405);
  }

  let payload: ValidateFileRequest;
  try {
    payload = await req.json();
  } catch {
    return jsonResponse({ valid: false, message: "Invalid JSON body" }, 400);
  }

  const { filename, file_type, file_size } = payload;

  if (!filename || typeof filename !== "string" || filename.trim() === "") {
    return jsonResponse({ valid: false, message: "filename is required" }, 400);
  }

  if (!file_type || typeof file_type !== "string") {
    return jsonResponse({ valid: false, message: "file_type is required" }, 400);
  }

  if (typeof file_size !== "number" || Number.isNaN(file_size)) {
    return jsonResponse({ valid: false, message: "file_size is required" }, 400);
  }

  if (!ALLOWED_MIME_TYPES.includes(file_type)) {
    return jsonResponse(
      { valid: false, message: "File type is not supported" },
      400,
    );
  }

  if (file_size <= 0) {
    return jsonResponse({ valid: false, message: "File is empty" }, 400);
  }

  if (file_size > MAX_FILE_SIZE) {
    return jsonResponse(
      { valid: false, message: "File exceeds maximum allowed size" },
      400,
    );
  }

  return jsonResponse({ valid: true, message: "File accepted" }, 200);
});
