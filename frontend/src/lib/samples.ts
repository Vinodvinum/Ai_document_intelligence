export type DocumentType = "auto" | "invoice" | "resume" | "report" | "generic";

export type SampleFile = {
  name: string;
  fileName: string;
  type: DocumentType;
  kind: "TXT" | "MD" | "PDF" | "PNG" | "CSV" | "JSON" | "JPG" | "JPEG" | "WEBP" | "BMP" | "TIF" | "TIFF";
};

export type SampleGroup = {
  label: string;
  type: DocumentType;
  files: SampleFile[];
};

export const sampleGroups: SampleGroup[] = [
  {
    label: "Invoice",
    type: "invoice",
    files: [
      { name: "Invoice text", fileName: "invoice.txt", type: "invoice", kind: "TXT" },
      { name: "Invoice PDF", fileName: "invoice_pdf_sample.pdf", type: "invoice", kind: "PDF" },
      { name: "Invoice image", fileName: "invoice_image_sample.png", type: "invoice", kind: "PNG" },
      { name: "Invoice CSV", fileName: "invoice_fields.csv", type: "invoice", kind: "CSV" },
      { name: "Invoice JSON", fileName: "extraction_payload.json", type: "invoice", kind: "JSON" }
    ]
  },
  {
    label: "Resume",
    type: "resume",
    files: [
      { name: "Resume text", fileName: "resume.txt", type: "resume", kind: "TXT" },
      { name: "Resume markdown", fileName: "resume.md", type: "resume", kind: "MD" },
      { name: "Resume PDF", fileName: "resume_pdf_sample.pdf", type: "resume", kind: "PDF" },
      { name: "Resume image", fileName: "resume_image_sample.png", type: "resume", kind: "PNG" },
      { name: "Resume CSV", fileName: "resume_fields.csv", type: "resume", kind: "CSV" },
      { name: "Resume JSON", fileName: "resume_payload.json", type: "resume", kind: "JSON" }
    ]
  },
  {
    label: "Report",
    type: "report",
    files: [
      { name: "Report text", fileName: "report.txt", type: "report", kind: "TXT" },
      { name: "Report markdown", fileName: "report.md", type: "report", kind: "MD" },
      { name: "Report PDF", fileName: "report_pdf_sample.pdf", type: "report", kind: "PDF" },
      { name: "Report image", fileName: "report_image_sample.png", type: "report", kind: "PNG" },
      { name: "Report CSV", fileName: "report_fields.csv", type: "report", kind: "CSV" },
      { name: "Report JSON", fileName: "report_payload.json", type: "report", kind: "JSON" }
    ]
  },
  {
    label: "Generic",
    type: "generic",
    files: [
      { name: "Generic text", fileName: "generic.txt", type: "generic", kind: "TXT" },
      { name: "Generic markdown", fileName: "generic.md", type: "generic", kind: "MD" },
      { name: "Generic PDF", fileName: "generic_pdf_sample.pdf", type: "generic", kind: "PDF" },
      { name: "Generic image", fileName: "generic_image_sample.png", type: "generic", kind: "PNG" },
      { name: "Generic CSV", fileName: "generic_fields.csv", type: "generic", kind: "CSV" },
      { name: "Generic JSON", fileName: "generic_payload.json", type: "generic", kind: "JSON" }
    ]
  },
  {
    label: "Image Formats",
    type: "invoice",
    files: [
      { name: "PNG", fileName: "invoice_image_sample.png", type: "invoice", kind: "PNG" },
      { name: "JPG", fileName: "invoice_image_sample.jpg", type: "invoice", kind: "JPG" },
      { name: "JPEG", fileName: "invoice_image_sample.jpeg", type: "invoice", kind: "JPEG" },
      { name: "WEBP", fileName: "invoice_image_sample.webp", type: "invoice", kind: "WEBP" },
      { name: "BMP", fileName: "invoice_image_sample.bmp", type: "invoice", kind: "BMP" },
      { name: "TIF", fileName: "invoice_image_sample.tif", type: "invoice", kind: "TIF" },
      { name: "TIFF", fileName: "invoice_image_sample.tiff", type: "invoice", kind: "TIFF" }
    ]
  }
];
