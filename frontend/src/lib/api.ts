import type { DocumentType } from "./samples";

export type ValidationReport = {
  valid: boolean;
  schema_name: string;
  missing_required_fields: string[];
  errors: unknown[];
};

export type FieldExtraction = {
  value: unknown;
  confidence: number;
  source_text?: string | null;
  page?: number | null;
  reason?: string | null;
};

export type ExtractedDocument = {
  trace_id: string;
  filename: string;
  document_type: "invoice" | "resume" | "report" | "generic";
  summary?: string | null;
  data: Record<string, unknown>;
  fields: Record<string, FieldExtraction>;
  field_confidence: Record<string, number>;
  overall_confidence: number;
  validation: ValidationReport;
  warnings: string[];
  metadata: {
    filename: string;
    file_type: string;
    mime_type?: string | null;
    page_count?: number | null;
    character_count: number;
    chunk_count: number;
    ocr_used: boolean;
    processing_ms: number;
  };
  model: string;
  created_at: string;
};

export type BatchExtractionResponse = {
  trace_id: string;
  documents: ExtractedDocument[];
  failed_documents: { filename: string; error: string; trace_id?: string | null }[];
  overall_confidence: number;
  created_at: string;
};

export const apiBaseUrl = () =>
  (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function extractBatch(files: File[], documentType: DocumentType): Promise<BatchExtractionResponse> {
  const form = new FormData();
  form.append("document_type", documentType);
  files.forEach((file) => form.append("files", file, file.name));

  const response = await fetch(`${apiBaseUrl()}/batch`, {
    method: "POST",
    body: form
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Extraction failed with ${response.status}`);
  }

  return response.json() as Promise<BatchExtractionResponse>;
}

export async function downloadExcel(files: File[], documentType: DocumentType): Promise<Blob> {
  const form = new FormData();
  form.append("document_type", documentType);
  files.forEach((file) => form.append("files", file, file.name));

  const response = await fetch(`${apiBaseUrl()}/batch/excel`, {
    method: "POST",
    body: form
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Excel export failed with ${response.status}`);
  }

  return response.blob();
}

export async function sampleToFile(fileName: string): Promise<File> {
  const response = await fetch(`/samples/${fileName}`);
  if (!response.ok) {
    throw new Error(`Could not load sample ${fileName}`);
  }
  const blob = await response.blob();
  return new File([blob], fileName, { type: blob.type || guessMime(fileName) });
}

function guessMime(fileName: string): string {
  const extension = fileName.split(".").pop()?.toLowerCase();
  if (extension === "pdf") return "application/pdf";
  if (extension === "png") return "image/png";
  if (extension === "jpg" || extension === "jpeg") return "image/jpeg";
  if (extension === "webp") return "image/webp";
  if (extension === "csv") return "text/csv";
  if (extension === "json") return "application/json";
  if (extension === "md") return "text/markdown";
  return "text/plain";
}
