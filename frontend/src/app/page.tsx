"use client";

import {
  AlertCircle,
  ArrowDownToLine,
  CheckCircle2,
  FileArchive,
  FileJson,
  FileSearch,
  FileSpreadsheet,
  Files,
  Loader2,
  Server,
  UploadCloud,
  X
} from "lucide-react";
import { ChangeEvent, useMemo, useState } from "react";
import {
  BatchExtractionResponse,
  ExtractedDocument,
  apiBaseUrl,
  downloadExcel,
  extractBatch,
  sampleToFile
} from "@/lib/api";
import { DocumentType, sampleGroups } from "@/lib/samples";

type QueuedFile = {
  id: string;
  file: File;
  source: "sample" | "upload";
};

const documentTypes: DocumentType[] = ["auto", "invoice", "resume", "report", "generic"];

export default function Home() {
  const [documentType, setDocumentType] = useState<DocumentType>("auto");
  const [activeGroup, setActiveGroup] = useState(sampleGroups[0].label);
  const [queue, setQueue] = useState<QueuedFile[]>([]);
  const [result, setResult] = useState<BatchExtractionResponse | null>(null);
  const [selectedDocument, setSelectedDocument] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [excelLoading, setExcelLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activeSampleGroup = sampleGroups.find((group) => group.label === activeGroup) ?? sampleGroups[0];
  const selectedResultDocument = useMemo(() => {
    if (!result?.documents.length) return null;
    return result.documents.find((document) => document.trace_id === selectedDocument) ?? result.documents[0];
  }, [result, selectedDocument]);

  async function addSample(fileName: string) {
    setError(null);
    const file = await sampleToFile(fileName);
    setQueue((current) => [
      ...current,
      { id: crypto.randomUUID(), file, source: "sample" }
    ]);
  }

  async function addGroupSamples() {
    setError(null);
    const files = await Promise.all(activeSampleGroup.files.map((sample) => sampleToFile(sample.fileName)));
    setDocumentType(activeSampleGroup.type);
    setQueue(
      files.map((file) => ({
        id: crypto.randomUUID(),
        file,
        source: "sample" as const
      }))
    );
  }

  function onUpload(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    if (!files.length) return;
    setError(null);
    setQueue((current) => [
      ...current,
      ...files.map((file) => ({
        id: crypto.randomUUID(),
        file,
        source: "upload" as const
      }))
    ]);
    event.target.value = "";
  }

  function removeQueuedFile(id: string) {
    setQueue((current) => current.filter((item) => item.id !== id));
  }

  async function runExtraction() {
    if (!queue.length) {
      setError("Add at least one sample or uploaded document.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const response = await extractBatch(queue.map((item) => item.file), documentType);
      setResult(response);
      setSelectedDocument(response.documents[0]?.trace_id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Extraction failed.");
    } finally {
      setLoading(false);
    }
  }

  async function exportExcel() {
    if (!queue.length) return;
    setExcelLoading(true);
    setError(null);
    try {
      const blob = await downloadExcel(queue.map((item) => item.file), documentType);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "document_extraction.xlsx";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Excel export failed.");
    } finally {
      setExcelLoading(false);
    }
  }

  function exportJson() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "document_extraction.json";
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <div className="eyebrow">
            <FileSearch size={16} />
            Production extraction workbench
          </div>
          <h1>AI Document Intelligence Engine</h1>
        </div>
        <div className="api-pill">
          <Server size={16} />
          <span>{apiBaseUrl()}</span>
        </div>
      </section>

      <section className="workspace-grid">
        <aside className="panel source-panel">
          <div className="panel-header">
            <h2>Sources</h2>
            <select value={documentType} onChange={(event) => setDocumentType(event.target.value as DocumentType)}>
              {documentTypes.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>

          <div className="sample-tabs">
            {sampleGroups.map((group) => (
              <button
                className={group.label === activeGroup ? "active" : ""}
                key={group.label}
                type="button"
                onClick={() => {
                  setActiveGroup(group.label);
                  setDocumentType(group.type);
                }}
              >
                {group.label}
              </button>
            ))}
          </div>

          <div className="sample-list">
            {activeSampleGroup.files.map((sample) => (
              <button className="sample-row" key={sample.fileName} type="button" onClick={() => addSample(sample.fileName)}>
                <span className="file-kind">{sample.kind}</span>
                <span>{sample.name}</span>
              </button>
            ))}
          </div>

          <button className="secondary-action" type="button" onClick={addGroupSamples}>
            <Files size={17} />
            Use this set
          </button>

          <label className="upload-zone">
            <UploadCloud size={22} />
            <span>Upload documents</span>
            <input
              type="file"
              multiple
              accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp,.txt,.md,.csv,.json"
              onChange={onUpload}
            />
          </label>
        </aside>

        <section className="panel queue-panel">
          <div className="panel-header">
            <h2>Queue</h2>
            <span className="count-pill">{queue.length} files</span>
          </div>

          <div className="queue-list">
            {queue.length === 0 ? (
              <div className="empty-state">
                <FileArchive size={28} />
                <span>No files queued</span>
              </div>
            ) : (
              queue.map((item) => (
                <div className="queue-row" key={item.id}>
                  <div>
                    <strong>{item.file.name}</strong>
                    <span>{formatBytes(item.file.size)} · {item.source}</span>
                  </div>
                  <button aria-label={`Remove ${item.file.name}`} type="button" onClick={() => removeQueuedFile(item.id)}>
                    <X size={16} />
                  </button>
                </div>
              ))
            )}
          </div>

          <div className="action-row">
            <button className="primary-action" type="button" onClick={runExtraction} disabled={loading}>
              {loading ? <Loader2 className="spin" size={18} /> : <FileSearch size={18} />}
              Extract
            </button>
            <button className="secondary-action" type="button" onClick={exportExcel} disabled={!queue.length || excelLoading}>
              {excelLoading ? <Loader2 className="spin" size={18} /> : <FileSpreadsheet size={18} />}
              Excel
            </button>
          </div>

          {error ? (
            <div className="error-box">
              <AlertCircle size={18} />
              <span>{error}</span>
            </div>
          ) : null}
        </section>

        <section className="panel result-panel">
          <div className="panel-header">
            <h2>Results</h2>
            <button className="ghost-action" type="button" onClick={exportJson} disabled={!result}>
              <FileJson size={17} />
              JSON
            </button>
          </div>

          {result ? (
            <>
              <div className="metrics-grid">
                <Metric label="Documents" value={String(result.documents.length)} />
                <Metric label="Failures" value={String(result.failed_documents.length)} tone={result.failed_documents.length ? "bad" : "good"} />
                <Metric label="Confidence" value={result.overall_confidence.toFixed(2)} />
                <Metric label="Trace" value={result.trace_id.slice(0, 8)} />
              </div>

              <div className="document-selector">
                {result.documents.map((document) => (
                  <button
                    className={selectedResultDocument?.trace_id === document.trace_id ? "active" : ""}
                    key={document.trace_id}
                    type="button"
                    onClick={() => setSelectedDocument(document.trace_id)}
                  >
                    {document.filename}
                  </button>
                ))}
              </div>

              {selectedResultDocument ? <DocumentResult document={selectedResultDocument} /> : null}
            </>
          ) : (
            <div className="result-empty">
              <ArrowDownToLine size={32} />
              <span>Run extraction to view structured output</span>
            </div>
          )}
        </section>
      </section>
    </main>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone?: "good" | "bad" }) {
  return (
    <div className={`metric ${tone ?? ""}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function DocumentResult({ document }: { document: ExtractedDocument }) {
  const rows = Object.entries(document.data);
  return (
    <div className="document-result">
      <div className="document-title-row">
        <div>
          <h3>{document.filename}</h3>
          <span>{document.document_type} · {document.model}</span>
        </div>
        <div className={document.validation.valid ? "status good" : "status warn"}>
          {document.validation.valid ? <CheckCircle2 size={17} /> : <AlertCircle size={17} />}
          {document.validation.valid ? "valid" : "review"}
        </div>
      </div>

      {document.warnings.length ? (
        <div className="warning-list">
          {document.warnings.map((warning) => (
            <span key={warning}>{warning}</span>
          ))}
        </div>
      ) : null}

      <div className="field-table">
        <div className="field-table-head">
          <span>Field</span>
          <span>Value</span>
          <span>Confidence</span>
        </div>
        {rows.map(([field, value]) => (
          <div className="field-row" key={field}>
            <span>{field}</span>
            <span>{renderValue(value)}</span>
            <span>
              <i style={{ width: `${Math.round((document.field_confidence[field] ?? 0) * 100)}%` }} />
              {(document.field_confidence[field] ?? 0).toFixed(2)}
            </span>
          </div>
        ))}
      </div>

      <details>
        <summary>Evidence and metadata</summary>
        <pre>{JSON.stringify({ fields: document.fields, validation: document.validation, metadata: document.metadata }, null, 2)}</pre>
      </details>
    </div>
  );
}

function renderValue(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.length ? JSON.stringify(value) : "";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
