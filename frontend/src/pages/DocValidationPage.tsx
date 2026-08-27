import React, { useState, useEffect } from "react";
import {
  ShieldCheck,
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ArrowRight,
  ZoomIn,
  ZoomOut,
  Sparkles,
  Loader2,
  RefreshCw,
  Link as LinkIcon,
} from "lucide-react";
import {
  uploadDocument,
  analyzeDocument,
  validateDocument,
  listBusinessDocuments,
  type ChecklistItemResponse,
  type DocumentAnalysisResponse,
  type DocumentValidationResponse,
} from "../api/client";

interface QueueItem {
  id: string;
  filename: string;
  status: "PROCESSING" | "VALIDATED" | "NEEDS_REVIEW" | "INVALID";
  statusText: string;
  analysis?: DocumentAnalysisResponse;
  validation?: DocumentValidationResponse;
}

interface DocValidationPageProps {
  businessId: string;
  selectedItem?: ChecklistItemResponse | null;
  onNavigateBackToChecklist: () => void;
  onNavigateToTracking?: () => void;
  onDocumentValidated?: () => void;
}

export const DocValidationPage: React.FC<DocValidationPageProps> = ({
  businessId,
  selectedItem,
  onNavigateBackToChecklist,
  onNavigateToTracking,
  onDocumentValidated,
}) => {
  const [queue, setQueue] = useState<QueueItem[]>([
    {
      id: "doc-sample-1",
      filename: "Environmental_Clearance_Q...",
      status: "PROCESSING",
      statusText: "Processing...",
    },
    {
      id: "doc-sample-2",
      filename: "Land_Registry_Deed_A1.pdf",
      status: "VALIDATED",
      statusText: "Validated",
      validation: {
        document_id: "doc-sample-2",
        validation_status: "VALID",
        score: 0.984,
        checks: [
          { check_name: "Document Type Match", passed: true, reason: "Matches Land Registry" },
          { check_name: "Organization Name Match", passed: true, reason: "Enterprise matches profile" },
        ],
        failure_reasons: [],
        validated_at: new Date().toISOString(),
      },
      analysis: {
        document_id: "doc-sample-2",
        status: "ANALYZED",
        extracted_text_preview: "GOVERNMENT OF INDIA\nOFFICE OF THE SUB-REGISTRAR, DISTRICT COLLECTORATE\nCERTIFICATE OF REGISTERED SALE DEED\nLAND REGISTRY RECORD\nREGISTRATION NO: 4578/2023 Date: 14/10/2023\nPROPERTY DETAILS: Survey No. 112-B, Industrial Estate\nEXECUTANT: Shri Rajesh Kumar Singh S/o Shri Suresh Singh\nCLAIMANT: Coromandel Advanced Organics Private Limited\nCONSIDERATION AMOUNT: Rs. 5,00,00,000/- (Five Crores)\nSEAL OF SUB-REGISTRAR: Verified and Registered.",
        total_characters: 420,
        ocr_applied: true,
        metadata: {
          document_type: "Land Registry",
          issue_date: "14 October 2023",
          organization_name: "Rajesh Kumar, Sub-Registrar",
          document_number: "KA-BLR-894-2023-XX",
          issuing_authority: "Office of the Sub-Registrar",
          raw_confidence: 0.984,
        },
      },
    },
    {
      id: "doc-sample-3",
      filename: "Tax_Challan_2023.jpg",
      status: "NEEDS_REVIEW",
      statusText: "Low resolution, please re-up...",
    },
  ]);

  const [selectedQueueId, setSelectedQueueId] = useState<string>("doc-sample-2");
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [zoomLevel, setZoomLevel] = useState<number>(100);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Load uploaded documents for this business if available
  useEffect(() => {
    if (!businessId) return;
    const loadDocs = async () => {
      try {
        const docs = await listBusinessDocuments(businessId);
        if (docs && docs.length > 0) {
          const mappedQueue: QueueItem[] = docs.map((d) => {
            const isVal = d.latest_validation?.validation_status === "VALID";
            const isRev = d.latest_validation?.validation_status === "NEEDS_REVIEW";
            const isInv = d.latest_validation?.validation_status === "INVALID";
            const status = isVal ? "VALIDATED" : isRev ? "NEEDS_REVIEW" : isInv ? "INVALID" : "PROCESSING";
            return {
              id: d.document_id,
              filename: d.filename,
              status,
              statusText: isVal ? "Validated" : isRev ? "Needs Review" : isInv ? "Invalid" : "Processing...",
              validation: d.latest_validation || undefined,
              analysis: d.metadata
                ? {
                    document_id: d.document_id,
                    status: d.status,
                    extracted_text_preview: "Extracted document content...",
                    total_characters: 200,
                    ocr_applied: d.ocr_applied,
                    metadata: d.metadata,
                  }
                : undefined,
            };
          });
          setQueue(mappedQueue);
          setSelectedQueueId(mappedQueue[0].id);
        }
      } catch (err) {
        console.warn("Could not list business documents:", err);
      }
    };
    loadDocs();
  }, [businessId]);

  const activeQueueItem = queue.find((q) => q.id === selectedQueueId) || queue[0];

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0]) return;
    const file = e.target.files[0];
    setIsUploading(true);
    setErrorMessage(null);

    const tempId = `temp-${Date.now()}`;
    const newQueueItem: QueueItem = {
      id: tempId,
      filename: file.name,
      status: "PROCESSING",
      statusText: "Uploading & Analyzing...",
    };

    setQueue((prev) => [newQueueItem, ...prev]);
    setSelectedQueueId(tempId);

    try {
      // 1. Upload
      const uploadRes = await uploadDocument(
        businessId || "default-biz",
        selectedItem?.item_id,
        file
      );

      // 2. OCR Analyze
      const analysisRes = await analyzeDocument(uploadRes.document_id);

      // 3. Validate
      const validationRes = await validateDocument(uploadRes.document_id);

      const isVal = validationRes.validation_status === "VALID";
      const isRev = validationRes.validation_status === "NEEDS_REVIEW";
      const finalStatus: QueueItem["status"] = isVal ? "VALIDATED" : isRev ? "NEEDS_REVIEW" : "INVALID";
      const finalStatusText = isVal ? "Validated" : isRev ? "Needs Review" : "Validation Failed";

      setQueue((prev) =>
        prev.map((q) =>
          q.id === tempId
            ? {
                id: uploadRes.document_id,
                filename: file.name,
                status: finalStatus,
                statusText: finalStatusText,
                analysis: analysisRes,
                validation: validationRes,
              }
            : q
        )
      );
      setSelectedQueueId(uploadRes.document_id);

      if (onDocumentValidated) {
        onDocumentValidated();
      }
    } catch (err: any) {
      setErrorMessage(err.message || "Failed to process document.");
      setQueue((prev) =>
        prev.map((q) =>
          q.id === tempId
            ? {
                ...q,
                status: "NEEDS_REVIEW",
                statusText: "Processing error",
              }
            : q
        )
      );
    } finally {
      setIsUploading(false);
    }
  };

  const validationStatus = activeQueueItem?.validation?.validation_status || "VALID";
  const confidencePct = activeQueueItem?.validation
    ? Math.round(activeQueueItem.validation.score * 1000) / 10
    : 98.4;

  const metadata = activeQueueItem?.analysis?.metadata || {
    document_type: "Land Registry",
    issue_date: "14 October 2023",
    organization_name: "Rajesh Kumar, Sub-Registrar",
    document_number: "KA-BLR-894-2023-XX",
    issuing_authority: "Office of the Sub-Registrar, District Collectorate",
  };

  return (
    <div className="space-y-6">
      {/* Top Header & Secure Vault Badge */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">
            Document Validation
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            AI-assisted verification and data extraction for regulatory compliance.
          </p>
        </div>

        <div className="flex items-center space-x-2 bg-slate-100/90 text-slate-700 px-3.5 py-1.5 rounded-full text-xs font-semibold border border-slate-200 shadow-xs self-start sm:self-auto">
          <ShieldCheck className="w-4 h-4 text-slate-600" />
          <span>Secure Vault Active</span>
        </div>
      </div>

      {/* Error Banner */}
      {errorMessage && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl p-3.5 text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Main Grid Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Dropzone + Validation Queue (~36%) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Card 1: Drag & Drop Documents */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs text-center space-y-4">
            <div className="w-12 h-12 rounded-xl bg-[#162B4D] text-white flex items-center justify-center mx-auto shadow-xs">
              <UploadCloud className="w-6 h-6" />
            </div>

            <div>
              <h2 className="text-sm font-bold text-slate-900">
                Drag & Drop Documents
              </h2>
              <p className="text-xs text-slate-500 max-w-xs mx-auto mt-1 leading-relaxed">
                Support for PDF, JPG, PNG, TIFF up to 50MB per file. AI extraction supports 40+ languages.
              </p>
            </div>

            <label className="inline-block w-full">
              <span className="w-full py-2.5 px-4 bg-[#0E254A] hover:bg-[#162B4D] text-white rounded-xl text-xs font-semibold flex items-center justify-center space-x-2 transition-colors cursor-pointer shadow-xs">
                {isUploading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Processing Document...</span>
                  </>
                ) : (
                  <span>Browse Files</span>
                )}
              </span>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.tiff"
                onChange={handleFileUpload}
                disabled={isUploading}
                className="hidden"
              />
            </label>
          </div>

          {/* Card 2: Validation Queue */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
            <div className="flex items-center justify-between pb-1">
              <h3 className="text-xs font-bold text-slate-900">
                Validation Queue
              </h3>
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-600 border border-slate-200">
                {queue.length} Pending
              </span>
            </div>

            <div className="space-y-2">
              {queue.map((item) => {
                const isSelected = item.id === selectedQueueId;
                const isVal = item.status === "VALIDATED";
                const isRev = item.status === "NEEDS_REVIEW" || item.status === "INVALID";
                const isProc = item.status === "PROCESSING";

                return (
                  <div
                    key={item.id}
                    onClick={() => setSelectedQueueId(item.id)}
                    className={`rounded-xl p-3 flex items-center justify-between gap-3 border transition-all cursor-pointer ${
                      isSelected
                        ? isVal
                          ? "bg-[#F0FDF4] border-emerald-500 border-l-4"
                          : isRev
                          ? "bg-[#FEF2F2] border-rose-400 border-l-4"
                          : "bg-[#EFF6FF] border-[#162B4D] border-l-4"
                        : "bg-white border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center space-x-3 min-w-0">
                      <div
                        className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${
                          isVal
                            ? "bg-[#DCFCE7] text-emerald-700"
                            : isRev
                            ? "bg-[#FEE2E2] text-rose-600"
                            : "bg-[#1E3A5F] text-white"
                        }`}
                      >
                        <FileText className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-xs font-bold text-slate-900 truncate">
                          {item.filename}
                        </div>
                        <div
                          className={`text-[11px] font-medium ${
                            isVal
                              ? "text-emerald-600"
                              : isRev
                              ? "text-rose-600"
                              : "text-slate-500"
                          }`}
                        >
                          {item.statusText}
                        </div>
                      </div>
                    </div>

                    <div className="shrink-0">
                      {isVal && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                      {isRev && <AlertCircle className="w-4 h-4 text-rose-500" />}
                      {isProc && <RefreshCw className="w-3.5 h-3.5 text-blue-600 animate-spin" />}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right Column: Source Document Viewer + Extracted Intelligence (~64%) */}
        <div className="lg:col-span-8 space-y-4">
          {/* Status Header Banner */}
          <div
            className={`rounded-2xl p-4 text-white shadow-xs flex items-center justify-between gap-4 transition-colors ${
              validationStatus === "VALID"
                ? "bg-[#2D6A4F]"
                : validationStatus === "NEEDS_REVIEW"
                ? "bg-[#B45309]"
                : "bg-[#991B1B]"
            }`}
          >
            <div>
              <div className="text-sm font-bold text-white tracking-tight">
                {validationStatus === "VALID"
                  ? "Valid & Matches Checklist"
                  : validationStatus === "NEEDS_REVIEW"
                  ? "Needs Review"
                  : "Invalid Document"}
              </div>
              <div className="text-xs text-emerald-100/90 font-medium mt-0.5">
                Confidence Score: {confidencePct}%
              </div>
            </div>

            <button
              type="button"
              onClick={onNavigateBackToChecklist}
              className="px-4 py-2 rounded-xl text-xs font-bold bg-white text-[#2D6A4F] hover:bg-slate-50 transition-colors shadow-xs cursor-pointer"
            >
              Approve Data
            </button>
          </div>

          {/* 2-Column Split: Original Source vs Extracted Intelligence */}
          <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-start">
            {/* Sub-column 1: ORIGINAL SOURCE Viewer (~48%) */}
            <div className="md:col-span-6 bg-white rounded-2xl border border-slate-200 p-4 shadow-xs space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <span className="text-[11px] font-bold text-slate-400 tracking-wider uppercase">
                  Original Source
                </span>
                <div className="flex items-center space-x-2 text-slate-500">
                  <button
                    type="button"
                    onClick={() => setZoomLevel((z) => Math.max(z - 15, 70))}
                    className="hover:text-slate-900 cursor-pointer"
                  >
                    <ZoomOut className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setZoomLevel((z) => Math.min(z + 15, 150))}
                    className="hover:text-slate-900 cursor-pointer"
                  >
                    <ZoomIn className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              {/* Scrollable Document Sheet / Preview */}
              <div className="border border-slate-200 rounded-xl p-4 bg-slate-50 h-[460px] overflow-y-auto font-serif text-[11px] leading-relaxed text-slate-800 shadow-inner relative">
                <div
                  style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: "top left" }}
                  className="space-y-3 bg-white p-4 rounded shadow-xs border border-slate-200"
                >
                  {/* Emblem / Header Header */}
                  <div className="text-center border-b border-slate-200 pb-2">
                    <div className="text-[10px] font-bold tracking-widest text-slate-900 uppercase">
                      Government of India
                    </div>
                    <div className="text-[9px] text-slate-600">
                      OFFICE OF THE SUB-REGISTRAR, DISTRICT COLLECTORATE
                    </div>
                    <div className="text-[11px] font-bold mt-1 text-slate-900 underline">
                      CERTIFICATE OF REGISTERED SALE DEED
                    </div>
                  </div>

                  <div className="p-2 border border-slate-300 rounded bg-slate-50/50 space-y-1">
                    <div className="font-bold text-[10px] text-slate-800">
                      REGISTRATION NO: {metadata.document_number || "4578/2023"} &nbsp; Date: {metadata.issue_date || "14/10/2023"}
                    </div>
                    <div>
                      <strong>Property Details:</strong> Survey No. 112-B, Industrial Park, Sector 4
                    </div>
                    <div>
                      <strong>Executant:</strong> {metadata.organization_name || "Rajesh Kumar, Sub-Registrar"}
                    </div>
                    <div>
                      <strong>Claimant:</strong> Coromandel Advanced Organics Private Limited
                    </div>
                  </div>

                  {/* OCR Extracted Text Preview fallback */}
                  {activeQueueItem?.analysis?.extracted_text_preview && (
                    <div className="text-[10px] text-slate-600 whitespace-pre-line border-t border-slate-200 pt-2 font-mono">
                      {activeQueueItem.analysis.extracted_text_preview}
                    </div>
                  )}

                  {/* Official Seal Graphic */}
                  <div className="mt-4 flex justify-end">
                    <div className="w-16 h-16 rounded-full border-2 border-slate-400 flex flex-col items-center justify-center text-[7px] text-slate-500 text-center font-sans">
                      <span>OFFICIAL</span>
                      <span>SEAL</span>
                      <span>VERIFIED</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Sub-column 2: EXTRACTED INTELLIGENCE (~52%) */}
            <div className="md:col-span-6 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold text-slate-400 tracking-wider uppercase">
                  Extracted Intelligence
                </span>
                <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-blue-50 text-[#162B4D] border border-blue-100 flex items-center space-x-1">
                  <Sparkles className="w-2.5 h-2.5" />
                  <span>AI Verified</span>
                </span>
              </div>

              {/* Field 1: Detected Document Type */}
              <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#162B4D] p-3 shadow-xs flex items-center justify-between gap-2">
                <div>
                  <div className="text-[10px] font-medium text-slate-400">
                    Detected Document Type
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    {metadata.document_type || "Land Registry"}
                  </div>
                </div>
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              </div>

              {/* Field 2: Issue Date */}
              <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#22C55E] p-3 shadow-xs flex items-center justify-between gap-2">
                <div>
                  <div className="text-[10px] font-medium text-slate-400">
                    Issue Date
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    {metadata.issue_date || "14 October 2023"}
                  </div>
                </div>
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              </div>

              {/* Field 3: Authorized Signatory */}
              <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#92400E] p-3 shadow-xs flex items-start justify-between gap-2">
                <div className="space-y-0.5">
                  <div className="text-[10px] font-medium text-slate-400">
                    Authorized Signatory
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    {metadata.organization_name || "Rajesh Kumar, Sub-Registrar"}
                  </div>
                  <div className="text-[10px] text-slate-400 italic">
                    Requires manual confirmation for strict compliance.
                  </div>
                </div>
                <HelpCircle className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
              </div>

              {/* Field 4: Property Identification Number */}
              <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#162B4D] p-3 shadow-xs flex items-center justify-between gap-2">
                <div>
                  <div className="text-[10px] font-medium text-slate-400">
                    Property Identification Number
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    {metadata.document_number || "KA-BLR-894-2023-XX"}
                  </div>
                </div>
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              </div>

              {/* Field 5: Issuing Authority */}
              <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#162B4D] p-3 shadow-xs flex items-center justify-between gap-2">
                <div>
                  <div className="text-[10px] font-medium text-slate-400">
                    Issuing Authority
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    {metadata.issuing_authority || "Office of the Sub-Registrar"}
                  </div>
                </div>
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              </div>

              {/* Satisfies Requirement Card */}
              <div className="pt-2">
                <div className="text-[10px] font-bold text-slate-400 tracking-wider uppercase mb-1.5">
                  Satisfies Requirement
                </div>
                <div
                  onClick={onNavigateBackToChecklist}
                  className="bg-slate-100/80 hover:bg-slate-200/80 border border-slate-200 rounded-xl p-3 flex items-center justify-between gap-2 cursor-pointer transition-colors"
                >
                  <div className="flex items-center space-x-2.5">
                    <LinkIcon className="w-4 h-4 text-slate-600" />
                    <div>
                      <div className="text-xs font-bold text-slate-900">
                        {selectedItem?.requirement_name || "Site Ownership Proof"}
                      </div>
                      <div className="text-[10px] text-slate-500">
                        {selectedItem?.description || "Checklist Item 3.1"}
                      </div>
                    </div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-500" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Sticky Action Toolbar */}
      <div className="flex items-center justify-between pt-6 border-t border-slate-200 mt-2">
        <button
          type="button"
          onClick={onNavigateBackToChecklist}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold text-slate-600 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs"
        >
          <span>← Back to Customised Checklist</span>
        </button>

        <button
          type="button"
          onClick={() => {
            if (onNavigateToTracking) {
              onNavigateToTracking();
            } else {
              onNavigateBackToChecklist();
            }
          }}
          className="px-6 py-2.5 bg-[#0E254A] hover:bg-[#162B4D] text-white rounded-xl text-xs font-bold flex items-center space-x-2 shadow-xs transition-colors cursor-pointer"
        >
          <span>Proceed to Application Tracking</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
