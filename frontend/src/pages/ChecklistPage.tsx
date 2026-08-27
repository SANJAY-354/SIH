import React, { useState, useMemo } from "react";
import {
  CheckCircle2,
  AlertCircle,
  Circle,
  Filter,
  UploadCloud,
  Lock,
  Lightbulb,
  Search,
  Loader2,
  FileCheck,
  ChevronRight,
} from "lucide-react";
import type {
  ChecklistResponse,
  ChecklistItemResponse,
  ChecklistItemStatus,
} from "../api/client";

interface ChecklistPageProps {
  checklist: ChecklistResponse | null;
  businessId?: string;
  isLoading?: boolean;
  errorMessage?: string | null;
  onNavigateToDocValidation: (item?: ChecklistItemResponse) => void;
  onRetry?: () => void;
  onBack?: () => void;
  onTrackApplication?: () => void;
}

export const ChecklistPage: React.FC<ChecklistPageProps> = ({
  checklist,
  isLoading = false,
  errorMessage = null,
  onNavigateToDocValidation,
  onRetry,
  onBack,
  onTrackApplication,
}) => {
  const [filterQuery, setFilterQuery] = useState<string>("");
  const [selectedStatusFilter, setSelectedStatusFilter] = useState<string>("ALL");

  // Group items by approval
  const groupedApprovals = useMemo(() => {
    if (!checklist || !checklist.items) return [];

    const groups: { [key: string]: { approval_id: string; approval_name: string; items: ChecklistItemResponse[] } } = {};

    checklist.items.forEach((item) => {
      const key = item.approval_id || "general";
      const name = item.approval_name || "Statutory Approval Requirements";
      if (!groups[key]) {
        groups[key] = {
          approval_id: key,
          approval_name: name,
          items: [],
        };
      }
      groups[key].items.push(item);
    });

    return Object.values(groups);
  }, [checklist]);

  // Calculate global validation metrics
  const stats = useMemo(() => {
    if (!checklist || !checklist.items || checklist.items.length === 0) {
      return { total: 0, valid: 0, needsReview: 0, missing: 0, pct: 0 };
    }

    let valid = 0;
    let needsReview = 0;
    let missing = 0;

    checklist.items.forEach((item) => {
      if (item.status === "VALID") valid++;
      else if (item.status === "NEEDS_REVIEW" || item.status === "INVALID") needsReview++;
      else missing++; // MISSING or UPLOADED
    });

    const total = checklist.items.length;
    const pct = total > 0 ? Math.round((valid / total) * 100) : 0;

    return { total, valid, needsReview, missing, pct };
  }, [checklist]);

  // Filter items
  const filteredGroups = useMemo(() => {
    return groupedApprovals.map((group) => {
      const matchingItems = group.items.filter((item) => {
        const matchesText =
          item.requirement_name.toLowerCase().includes(filterQuery.toLowerCase()) ||
          (item.description && item.description.toLowerCase().includes(filterQuery.toLowerCase())) ||
          item.source_reference.toLowerCase().includes(filterQuery.toLowerCase());

        const matchesStatus =
          selectedStatusFilter === "ALL" ||
          (selectedStatusFilter === "VALID" && item.status === "VALID") ||
          (selectedStatusFilter === "MISSING" && item.status === "MISSING") ||
          (selectedStatusFilter === "REVIEW" && (item.status === "NEEDS_REVIEW" || item.status === "INVALID"));

        return matchesText && matchesStatus;
      });

      return {
        ...group,
        items: matchingItems,
      };
    });
  }, [groupedApprovals, filterQuery, selectedStatusFilter]);

  // Loading State
  if (isLoading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <Loader2 className="w-10 h-10 text-[#162B4D] animate-spin" />
        <div>
          <h2 className="text-base font-bold text-slate-800">
            Loading Customised Checklist
          </h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Retrieving statutory document requirements and compliance dossiers...
          </p>
        </div>
      </div>
    );
  }

  // Error State
  if (errorMessage) {
    return (
      <div className="bg-white rounded-2xl border border-rose-200 p-10 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <div className="w-12 h-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center">
          <AlertCircle className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">
            Checklist Unavailable
          </h2>
          <p className="text-xs text-rose-600 max-w-md mt-1">{errorMessage}</p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="px-4 py-2 bg-[#0E254A] text-white rounded-lg text-xs font-semibold hover:bg-[#162B4D] transition-colors cursor-pointer"
          >
            Retry Loading
          </button>
        )}
      </div>
    );
  }

  // Empty State
  if (!checklist || !checklist.items || checklist.items.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center">
          <FileCheck className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">
            No Checklist Generated Yet
          </h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Please run Approval Identification first to generate your customised compliance checklist.
          </p>
        </div>
      </div>
    );
  }

  // SVG Circular progress values
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (stats.pct / 100) * circumference;

  const renderStatusBadge = (status: ChecklistItemStatus) => {
    switch (status) {
      case "VALID":
        return (
          <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#DCFCE7] text-[#15803D]">
            Valid
          </span>
        );
      case "NEEDS_REVIEW":
        return (
          <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#FEE2E2] text-[#DC2626]">
            Needs Review
          </span>
        );
      case "INVALID":
        return (
          <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#FEE2E2] text-[#DC2626]">
            Invalid
          </span>
        );
      case "UPLOADED":
        return (
          <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#E0F2FE] text-[#0369A1]">
            Uploaded
          </span>
        );
      case "MISSING":
      default:
        return (
          <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#F1F5F9] text-[#475569]">
            Missing
          </span>
        );
    }
  };

  const renderStatusIcon = (status: ChecklistItemStatus) => {
    switch (status) {
      case "VALID":
        return (
          <div className="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 mt-0.5">
            <CheckCircle2 className="w-4 h-4" />
          </div>
        );
      case "NEEDS_REVIEW":
      case "INVALID":
        return (
          <div className="w-5 h-5 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center shrink-0 mt-0.5">
            <AlertCircle className="w-4 h-4" />
          </div>
        );
      case "UPLOADED":
        return (
          <div className="w-5 h-5 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center shrink-0 mt-0.5">
            <UploadCloud className="w-4 h-4" />
          </div>
        );
      case "MISSING":
      default:
        return (
          <div className="w-5 h-5 rounded-full text-slate-300 flex items-center justify-center shrink-0 mt-0.5">
            <Circle className="w-4 h-4" />
          </div>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Page Action Toolbar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">
            Customised Checklist
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Ensure all required documents are validated for Phase 1 approvals.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <div className="relative">
            <input
              type="text"
              placeholder="Search checklist..."
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
              className="bg-white border border-slate-200 rounded-lg pl-7 pr-3 py-1.5 text-xs text-slate-800 placeholder-slate-400 focus:outline-hidden focus:border-slate-400 w-44"
            />
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2 top-2" />
          </div>

          <button
            type="button"
            onClick={() => {
              // Toggle status filter cycle
              const next =
                selectedStatusFilter === "ALL"
                  ? "MISSING"
                  : selectedStatusFilter === "MISSING"
                  ? "REVIEW"
                  : selectedStatusFilter === "REVIEW"
                  ? "VALID"
                  : "ALL";
              setSelectedStatusFilter(next);
            }}
            className="px-3.5 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition-colors flex items-center space-x-1.5 cursor-pointer shadow-xs"
          >
            <Filter className="w-3.5 h-3.5" />
            <span>Filter {selectedStatusFilter !== "ALL" ? `(${selectedStatusFilter})` : ""}</span>
          </button>

          <button
            type="button"
            onClick={() => onNavigateToDocValidation()}
            className="px-4 py-2 rounded-lg text-xs font-semibold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors flex items-center space-x-2 shadow-xs cursor-pointer"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload Documents for Validation</span>
          </button>
        </div>
      </div>

      {/* Main 2-Column Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Approval Groups & Document Checklist Items (~68%) */}
        <div className="lg:col-span-8 space-y-6">
          {filteredGroups.map((group) => {
            const validCount = group.items.filter((i) => i.status === "VALID").length;
            const totalCount = group.items.length;

            return (
              <div
                key={group.approval_id}
                className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4"
              >
                {/* Group Header */}
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-bold text-slate-900">
                    {group.approval_name} Requirements
                  </h2>
                  <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#1B3252] text-white">
                    {validCount} of {totalCount} Valid
                  </span>
                </div>

                {/* Items List */}
                <div className="space-y-3 pt-1">
                  {group.items.map((item) => {
                    const isComplete = item.status === "VALID";

                    return (
                      <div
                        key={item.item_id}
                        onClick={() => {
                          if (!isComplete) {
                            onNavigateToDocValidation(item);
                          }
                        }}
                        className={`border border-slate-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all ${
                          !isComplete
                            ? "cursor-pointer hover:border-slate-400 hover:shadow-xs bg-white"
                            : "bg-slate-50/50"
                        }`}
                      >
                        {/* Left: Icon + Requirement Info */}
                        <div className="flex items-start space-x-3.5 min-w-0">
                          {renderStatusIcon(item.status)}

                          <div className="space-y-0.5 min-w-0">
                            <div className="flex items-center space-x-2 flex-wrap">
                              <span className="text-xs font-bold text-slate-900">
                                {item.requirement_name}
                              </span>
                              {item.mandatory && (
                                <span className="text-[10px] font-bold text-rose-600 bg-rose-50 px-1.5 py-0.5 rounded border border-rose-100">
                                  Mandatory
                                </span>
                              )}
                            </div>

                            <p className="text-[11px] text-slate-500">
                              {item.description || item.source_reference}
                            </p>
                          </div>
                        </div>

                        {/* Right: Tag + Status Badge + Navigation Indicator */}
                        <div className="flex items-center space-x-3 shrink-0 self-end sm:self-center">
                          <span className="text-[10px] font-bold text-slate-400 tracking-wider uppercase">
                            {item.requirement_type || "ONE-TIME"}
                          </span>

                          {renderStatusBadge(item.status)}

                          {!isComplete && (
                            <ChevronRight className="w-4 h-4 text-slate-400 hidden sm:block" />
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}

          {/* Locked / Future Phase Card */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3 opacity-80">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-500">
                Factory License Documentation
              </h2>
              <span className="px-3 py-0.5 rounded-md text-xs font-medium bg-slate-100 text-slate-500 border border-slate-200">
                Locked
              </span>
            </div>

            <div className="bg-slate-50 border border-dashed border-slate-200 rounded-xl p-4 flex items-center justify-center space-x-2 text-xs text-slate-500">
              <Lock className="w-3.5 h-3.5 text-slate-400" />
              <span>Complete CTE phase to unlock</span>
            </div>
          </div>
        </div>

        {/* Right Column: Validation Summary & Pro Tip (~32%) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Card 1: Validation Summary */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-6">
            <h3 className="text-sm font-bold text-slate-900 tracking-tight">
              Validation Summary
            </h3>

            {/* Circular Donut Ring Chart */}
            <div className="flex justify-center py-2">
              <div className="relative w-36 h-36 flex items-center justify-center">
                <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
                  {/* Track Circle */}
                  <circle
                    cx="50"
                    cy="50"
                    r={radius}
                    className="text-slate-100"
                    strokeWidth="11"
                    stroke="currentColor"
                    fill="transparent"
                  />
                  {/* Fill Circle */}
                  <circle
                    cx="50"
                    cy="50"
                    r={radius}
                    className="text-[#0E254A] transition-all duration-700 ease-out"
                    strokeWidth="11"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                    strokeLinecap="round"
                    stroke="currentColor"
                    fill="transparent"
                  />
                </svg>

                {/* Center Content */}
                <div className="absolute flex flex-col items-center justify-center text-center">
                  <span className="text-2xl font-bold tracking-tight text-slate-900">
                    {stats.pct}%
                  </span>
                  <span className="text-[11px] font-medium text-slate-400 -mt-0.5">
                    Complete
                  </span>
                </div>
              </div>
            </div>

            {/* Status Breakdown Legend */}
            <div className="space-y-3 text-xs pt-2 border-t border-slate-100">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                  <span className="text-slate-700 font-medium">Valid</span>
                </div>
                <span className="font-bold text-slate-900">{stats.valid}</span>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                  <span className="text-slate-700 font-medium">Needs Review</span>
                </div>
                <span className="font-bold text-slate-900">{stats.needsReview}</span>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-slate-400" />
                  <span className="text-slate-700 font-medium">Missing</span>
                </div>
                <span className="font-bold text-slate-900">{stats.missing}</span>
              </div>
            </div>
          </div>

          {/* Card 2: Pro Tip (Dark Chocolate/Amber Container) */}
          <div className="bg-[#3D1A04] rounded-2xl p-5 text-amber-100 shadow-sm space-y-2">
            <div className="flex items-center space-x-2 text-amber-400">
              <Lightbulb className="w-4 h-4" />
              <h4 className="text-xs font-bold uppercase tracking-wider">
                Pro Tip
              </h4>
            </div>

            <p className="text-xs text-amber-200/90 leading-relaxed font-normal">
              Ensure your Site Plan Layout includes GPS coordinates before uploading to expedite validation.
            </p>
          </div>
        </div>
      </div>

      {/* ── Bottom Journey Footer ──────────────────────────────────── */}
      <div className="flex items-center justify-between pt-6 border-t border-slate-200 mt-2">
        <button
          type="button"
          onClick={onBack}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold text-slate-600 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs"
        >
          <span>← Back to Approval Intel</span>
        </button>

        <div className="flex items-center space-x-3">
          <button
            type="button"
            onClick={() => onNavigateToDocValidation()}
            className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs"
          >
            <span>Upload Documents</span>
          </button>

          <button
            type="button"
            onClick={onTrackApplication}
            disabled={!onTrackApplication}
            className="flex items-center space-x-2 px-5 py-2.5 rounded-xl text-xs font-bold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors cursor-pointer shadow-xs disabled:opacity-50"
          >
            <span>Track Application</span>
            <span>→</span>
          </button>
        </div>
      </div>
    </div>
  );
};
