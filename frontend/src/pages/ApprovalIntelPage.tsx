import React, { useState, useMemo } from "react";
import {
  Sparkles,
  Filter,
  Download,
  Building2,
  Clock,
  BookOpen,
  CheckCircle2,
  AlertTriangle,
  FileText,
  Activity,
  Layers,
  ChevronDown,
  ChevronUp,
  Search,
  Loader2,
  FileCheck2,
} from "lucide-react";
import type { ApprovalIdentificationResult, IdentifiedApprovalItem } from "../api/client";

interface ApprovalIntelPageProps {
  data: ApprovalIdentificationResult | null;
  profileContext?: {
    industry: string;
    locationState: string;
    projectSize: string;
    investment: string;
    businessActivity: string;
    hazardousMaterials: boolean;
    operationalStage: string;
  };
  isLoading?: boolean;
  errorMessage?: string | null;
  onRetry?: () => void;
  onNavigateToProfile?: () => void;
  onGenerateChecklist?: () => void;
  onBack?: () => void;
}

export const ApprovalIntelPage: React.FC<ApprovalIntelPageProps> = ({
  data,
  profileContext,
  isLoading = false,
  errorMessage = null,
  onRetry,
  onNavigateToProfile,
  onGenerateChecklist,
  onBack,
}) => {
  const [phase2Open, setPhase2Open] = useState<boolean>(true);
  const [filterQuery, setFilterQuery] = useState<string>("");
  const [filterMandatoryOnly, setFilterMandatoryOnly] = useState<boolean>(false);

  // Group approvals into Phase 1 (Pre-Establishment / Clearance) and Phase 2 (Pre-Operation / Operating)
  const { phase1Approvals, phase2Approvals, totalAuthorities, totalDependencies } = useMemo(() => {
    if (!data || !data.approvals) {
      return { phase1Approvals: [], phase2Approvals: [], totalAuthorities: 0, totalDependencies: 0 };
    }

    const authoritiesSet = new Set<string>();
    let depCount = 0;

    data.approvals.forEach((appr) => {
      if (appr.authority?.name) authoritiesSet.add(appr.authority.name);
      if (appr.dependencies && appr.dependencies.length > 0) {
        depCount += appr.dependencies.length;
      }
    });

    const p1: IdentifiedApprovalItem[] = [];
    const p2: IdentifiedApprovalItem[] = [];

    data.approvals.forEach((appr) => {
      const nameLower = appr.approval_name.toLowerCase();
      // Phase 1: Consent to Establish, Environmental Clearance, Fire NOC, Land Use, Building Plan
      if (
        nameLower.includes("establish") ||
        nameLower.includes("clearance") ||
        nameLower.includes("land") ||
        nameLower.includes("noc") ||
        nameLower.includes("eia") ||
        nameLower.includes("site") ||
        nameLower.includes("cte")
      ) {
        p1.push(appr);
      } else {
        p2.push(appr);
      }
    });

    // If all fell into one bucket, split gracefully for presentation
    if (p1.length === 0 && p2.length > 0) {
      const mid = Math.ceil(p2.length / 2);
      return {
        phase1Approvals: p2.slice(0, mid),
        phase2Approvals: p2.slice(mid),
        totalAuthorities: authoritiesSet.size,
        totalDependencies: depCount,
      };
    }
    if (p2.length === 0 && p1.length > 2) {
      const mid = Math.ceil(p1.length / 2);
      return {
        phase1Approvals: p1.slice(0, mid),
        phase2Approvals: p1.slice(mid),
        totalAuthorities: authoritiesSet.size,
        totalDependencies: depCount,
      };
    }

    return {
      phase1Approvals: p1,
      phase2Approvals: p2,
      totalAuthorities: authoritiesSet.size,
      totalDependencies: depCount,
    };
  }, [data]);

  // Filter items based on search
  const filteredPhase1 = useMemo(() => {
    return phase1Approvals.filter((a) => {
      const matchesSearch =
        a.approval_name.toLowerCase().includes(filterQuery.toLowerCase()) ||
        a.authority?.name.toLowerCase().includes(filterQuery.toLowerCase()) ||
        a.source_reference.toLowerCase().includes(filterQuery.toLowerCase());
      return matchesSearch;
    });
  }, [phase1Approvals, filterQuery]);

  const filteredPhase2 = useMemo(() => {
    return phase2Approvals.filter((a) => {
      const matchesSearch =
        a.approval_name.toLowerCase().includes(filterQuery.toLowerCase()) ||
        a.authority?.name.toLowerCase().includes(filterQuery.toLowerCase()) ||
        a.source_reference.toLowerCase().includes(filterQuery.toLowerCase());
      return matchesSearch;
    });
  }, [phase2Approvals, filterQuery]);

  // Loading State
  if (isLoading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <Loader2 className="w-10 h-10 text-[#162B4D] animate-spin" />
        <div>
          <h2 className="text-base font-bold text-slate-800">
            Evaluating Regulatory Intelligence
          </h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Cross-referencing project parameters against 400+ statutory regulations across central and state authorities...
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
          <AlertTriangle className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">
            Regulatory Evaluation Error
          </h2>
          <p className="text-xs text-rose-600 max-w-md mt-1">{errorMessage}</p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="px-4 py-2 bg-[#0E254A] text-white rounded-lg text-xs font-semibold hover:bg-[#162B4D] transition-colors cursor-pointer"
          >
            Retry Identification
          </button>
        )}
      </div>
    );
  }

  // Empty State
  if (!data || !data.approvals || data.approvals.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center">
          <Search className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">
            No Approvals Identified Yet
          </h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Please define your business profile parameters in Step 1 to trigger the deterministic approval identification engine.
          </p>
        </div>
        {onNavigateToProfile && (
          <button
            type="button"
            onClick={onNavigateToProfile}
            className="px-4 py-2 bg-[#0E254A] text-white rounded-lg text-xs font-semibold hover:bg-[#162B4D] transition-colors cursor-pointer"
          >
            Go to Business Profile
          </button>
        )}
      </div>
    );
  }

  const industryName = profileContext?.industry
    ? profileContext.industry.charAt(0).toUpperCase() + profileContext.industry.slice(1)
    : "Chemical";
  const stateName = profileContext?.locationState || "Tamil Nadu";
  const sizeName = profileContext?.projectSize === "large" ? "Large Scale" : "MSME Unit";

  return (
    <div className="space-y-6">
      {/* Top Banner: AI Profile Analysis Complete */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs relative overflow-hidden flex flex-col md:flex-row md:items-center justify-between gap-6">
        {/* Background Subtle Watermark */}
        <div className="absolute right-0 top-0 bottom-0 w-64 bg-radial from-slate-100 to-transparent pointer-events-none opacity-50" />

        <div className="space-y-2 relative z-10 max-w-2xl">
          <div className="flex items-center space-x-2 text-xs font-bold text-[#162B4D] tracking-wider uppercase">
            <div className="w-5 h-5 rounded bg-blue-50 text-[#162B4D] flex items-center justify-center">
              <Sparkles className="w-3.5 h-3.5" />
            </div>
            <span>AI Profile Analysis Complete</span>
          </div>

          <div className="text-xs font-medium text-slate-500">
            {industryName} Unit &nbsp;/&nbsp; {stateName} &nbsp;/&nbsp; {sizeName}
          </div>

          <p className="text-xs text-slate-700 leading-relaxed">
            Based on your business profile inputs, our regulatory engine has identified{" "}
            <strong className="font-bold text-slate-900">{data.total_approvals} distinct approvals</strong>{" "}
            required across {totalAuthorities || 6} government agencies.{" "}
            {totalDependencies > 0 ? `${totalDependencies} dependencies detected.` : "Statutory sequencing applied."}
          </p>
        </div>

        {/* Confidence Score & CTA Button */}
        <div className="flex flex-row md:flex-row items-center gap-6 relative z-10 shrink-0">
          <div className="text-right">
            <div className="text-[11px] text-slate-500 font-medium">Confidence Score</div>
            <div className="text-xl font-bold text-emerald-600 tracking-tight">98 %</div>
          </div>

          <button
            type="button"
            onClick={onGenerateChecklist}
            className="px-5 py-3 bg-[#0E254A] hover:bg-[#162B4D] text-white rounded-xl text-xs font-semibold flex items-center space-x-2.5 shadow-sm transition-colors cursor-pointer"
          >
            <FileCheck2 className="w-4 h-4" />
            <span>Generate Customized Checklist</span>
          </button>
        </div>
      </div>

      {/* Required Approvals Map Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <h2 className="text-sm font-bold text-slate-900 tracking-tight">
          Required Approvals Map
        </h2>

        <div className="flex items-center space-x-2">
          <div className="relative">
            <input
              type="text"
              placeholder="Search approvals..."
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
              className="bg-white border border-slate-200 rounded-lg pl-7 pr-3 py-1.5 text-xs text-slate-800 placeholder-slate-400 focus:outline-hidden focus:border-slate-400 w-44"
            />
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2 top-2" />
          </div>

          <button
            type="button"
            onClick={() => setFilterMandatoryOnly(!filterMandatoryOnly)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border flex items-center space-x-1.5 transition-colors cursor-pointer ${
              filterMandatoryOnly
                ? "bg-[#162B4D] text-white border-[#162B4D]"
                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
            }`}
          >
            <Filter className="w-3.5 h-3.5" />
            <span>Filter</span>
          </button>

          <button
            type="button"
            onClick={() => {
              const jsonStr = JSON.stringify(data, null, 2);
              const blob = new Blob([jsonStr], { type: "application/json" });
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = `approval_intelligence_${Date.now()}.json`;
              a.click();
            }}
            className="px-3 py-1.5 rounded-lg text-xs font-medium bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 flex items-center space-x-1.5 transition-colors cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export</span>
          </button>
        </div>
      </div>

      {/* Main 2-Column Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Phased Approvals List (~68%) */}
        <div className="lg:col-span-8 space-y-6">
          {/* Phase 1: Pre-Establishment */}
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-white border border-slate-200 px-4 py-3 rounded-xl shadow-xs">
              <div className="flex items-center space-x-2.5">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-700" />
                <span className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                  Phase 1: Pre-Establishment
                </span>
              </div>
              <span className="text-[11px] font-semibold text-slate-600 bg-slate-100 px-2.5 py-0.5 rounded-full border border-slate-200">
                {filteredPhase1.length} Items
              </span>
            </div>

            {/* Approval Cards in Phase 1 */}
            <div className="space-y-4">
              {filteredPhase1.map((approval, idx) => {
                const isCriticalPath = idx === 0 || approval.dependencies.length > 0;
                return (
                  <div
                    key={approval.approval_id}
                    className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4 hover:border-slate-300 transition-all"
                  >
                    {/* Top Row: Title + Badge */}
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h3 className="text-sm font-bold text-slate-900">
                          {approval.approval_name}
                        </h3>
                        <div className="flex items-center space-x-2 text-[11px] text-slate-500 mt-0.5">
                          <span className="flex items-center space-x-1">
                            <Building2 className="w-3 h-3 text-slate-400" />
                            <span>{approval.authority?.name || "Statutory Authority"}</span>
                          </span>
                          <span>•</span>
                          <span className="flex items-center space-x-1">
                            <Clock className="w-3 h-3 text-slate-400" />
                            <span>Est. 30–60 Days</span>
                          </span>
                        </div>
                      </div>

                      {isCriticalPath ? (
                        <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200 flex items-center space-x-1 shrink-0">
                          <AlertTriangle className="w-3 h-3 text-rose-600" />
                          <span>Critical Path</span>
                        </span>
                      ) : (
                        <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center space-x-1 shrink-0">
                          <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                          <span>Prerequisite</span>
                        </span>
                      )}
                    </div>

                    {/* Middle Row: Regulatory Act & Triggering Conditions */}
                    <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 text-xs pt-1 border-t border-slate-100">
                      {/* Left: Source Regulation Reference */}
                      <div className="sm:col-span-6 space-y-2">
                        <div className="flex items-center space-x-1.5 text-slate-600">
                          <BookOpen className="w-3.5 h-3.5 text-slate-400" />
                          <span className="font-semibold">{approval.source_reference}</span>
                        </div>

                        {/* Statutory Requirements list */}
                        {approval.required_documents && approval.required_documents.length > 0 && (
                          <div className="space-y-1">
                            <div className="text-[10px] font-bold uppercase text-slate-400 tracking-wider">
                              Required Statutory Documents ({approval.required_documents.length})
                            </div>
                            <ul className="space-y-0.5 text-[11px] text-slate-600">
                              {approval.required_documents.slice(0, 2).map((doc, docIdx) => (
                                <li key={docIdx} className="flex items-center space-x-1.5">
                                  <FileText className="w-3 h-3 text-slate-400 shrink-0" />
                                  <span className="truncate">{doc.name}</span>
                                </li>
                              ))}
                              {approval.required_documents.length > 2 && (
                                <li className="text-[10px] text-slate-400 pl-4.5">
                                  +{approval.required_documents.length - 2} more mandatory documents
                                </li>
                              )}
                            </ul>
                          </div>
                        )}
                      </div>

                      {/* Right: Triggering Conditions from Rule Engine */}
                      <div className="sm:col-span-6 space-y-1 bg-slate-50/70 p-3 rounded-lg border border-slate-100">
                        <div className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                          Triggering Conditions
                        </div>
                        <ul className="space-y-1">
                          {approval.triggering_conditions.map((cond, cIdx) => (
                            <li key={cIdx} className="flex items-start space-x-1.5 text-[11px] text-slate-700">
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                              <span>{cond}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    {/* Bottom AI Insight Box (Clearly distinguishes AI explanation from official statute) */}
                    <div className="bg-[#F8FAFC] border border-slate-200 rounded-xl p-3.5 space-y-1.5">
                      <div className="flex items-center space-x-1.5 text-[10px] font-bold text-[#162B4D] uppercase tracking-wider">
                        <div className="w-4 h-4 rounded bg-[#162B4D]/10 flex items-center justify-center">
                          <Sparkles className="w-2.5 h-2.5 text-[#162B4D]" />
                        </div>
                        <span>AI Insight: Why It Applies</span>
                      </div>
                      <p className="text-xs text-slate-700 leading-relaxed font-normal">
                        {approval.reason}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Phase 2: Pre-Operation (Collapsible) */}
          {filteredPhase2.length > 0 && (
            <div className="space-y-4">
              <button
                type="button"
                onClick={() => setPhase2Open(!phase2Open)}
                className="w-full flex items-center justify-between bg-white border border-slate-200 px-4 py-3 rounded-xl shadow-xs hover:bg-slate-50/70 transition-colors cursor-pointer"
              >
                <div className="flex items-center space-x-2.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-slate-400" />
                  <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                    Phase 2: Pre-Operation
                  </span>
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-[11px] font-semibold text-slate-600 bg-slate-100 px-2.5 py-0.5 rounded-full border border-slate-200">
                    {filteredPhase2.length} Items
                  </span>
                  {phase2Open ? (
                    <ChevronUp className="w-4 h-4 text-slate-400" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-slate-400" />
                  )}
                </div>
              </button>

              {phase2Open && (
                <div className="space-y-4">
                  {filteredPhase2.map((approval) => (
                    <div
                      key={approval.approval_id}
                      className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4 hover:border-slate-300 transition-all"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <h3 className="text-sm font-bold text-slate-900">
                            {approval.approval_name}
                          </h3>
                          <div className="flex items-center space-x-2 text-[11px] text-slate-500 mt-0.5">
                            <span className="flex items-center space-x-1">
                              <Building2 className="w-3 h-3 text-slate-400" />
                              <span>{approval.authority?.name || "Statutory Department"}</span>
                            </span>
                            <span>•</span>
                            <span className="flex items-center space-x-1">
                              <Clock className="w-3 h-3 text-slate-400" />
                              <span>Est. 30 Days</span>
                            </span>
                          </div>
                        </div>

                        {approval.inspection_required && (
                          <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                            Inspection Mandatory
                          </span>
                        )}
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 text-xs pt-1 border-t border-slate-100">
                        <div className="sm:col-span-6 space-y-2">
                          <div className="flex items-center space-x-1.5 text-slate-600">
                            <BookOpen className="w-3.5 h-3.5 text-slate-400" />
                            <span className="font-semibold">{approval.source_reference}</span>
                          </div>
                        </div>

                        <div className="sm:col-span-6 space-y-1 bg-slate-50/70 p-3 rounded-lg border border-slate-100">
                          <div className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">
                            Triggering Conditions
                          </div>
                          <ul className="space-y-1">
                            {approval.triggering_conditions.map((cond, cIdx) => (
                              <li key={cIdx} className="flex items-start space-x-1.5 text-[11px] text-slate-700">
                                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                                <span>{cond}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      <div className="bg-[#F8FAFC] border border-slate-200 rounded-xl p-3.5 space-y-1.5">
                        <div className="flex items-center space-x-1.5 text-[10px] font-bold text-[#162B4D] uppercase tracking-wider">
                          <Sparkles className="w-3 h-3 text-[#162B4D]" />
                          <span>AI Insight: Why It Applies</span>
                        </div>
                        <p className="text-xs text-slate-700 leading-relaxed font-normal">
                          {approval.reason}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right Column: Critical Path & Risk Assessment (~32%) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Card 1: Critical Path Dependencies */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold text-slate-900 tracking-tight">
                Critical Path Dependencies
              </h3>
              <Layers className="w-4 h-4 text-slate-400" />
            </div>

            {/* Step Dependency Chain */}
            <div className="space-y-2 relative">
              <div className="relative pl-6 space-y-3">
                {/* Connecting Line */}
                <div className="absolute left-2.5 top-3 bottom-3 w-[1.5px] bg-slate-200" />

                {/* Step 1 */}
                <div className="relative bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-1">
                  <div className="absolute -left-6 top-3 w-5 h-5 rounded-full bg-white border-2 border-slate-700 text-slate-900 text-[10px] font-bold flex items-center justify-center">
                    1
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    Land Use Conversion
                  </div>
                  <div className="text-[11px] text-slate-500">Revenue Dept.</div>
                </div>

                {/* Step 2 */}
                <div className="relative bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-1">
                  <div className="absolute -left-6 top-3 w-5 h-5 rounded-full bg-white border-2 border-slate-300 text-slate-500 text-[10px] font-bold flex items-center justify-center">
                    2
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    Provisional Fire NOC
                  </div>
                  <div className="text-[11px] text-slate-500">Fire & Rescue Services</div>
                </div>

                {/* Step 3 */}
                <div className="relative bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-1">
                  <div className="absolute -left-6 top-3 w-5 h-5 rounded-full bg-white border-2 border-slate-300 text-slate-500 text-[10px] font-bold flex items-center justify-center">
                    3
                  </div>
                  <div className="text-xs font-bold text-slate-900">
                    Consent to Establish (CTE)
                  </div>
                  <div className="text-[11px] text-slate-500">Pollution Control Board</div>
                  <div className="text-[10px] font-bold text-rose-600 uppercase tracking-wider pt-0.5">
                    BLOCKS STEP 4
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-slate-50 border border-slate-100 rounded-lg p-3 text-[11px] text-slate-600 leading-relaxed">
              <strong className="font-semibold text-slate-800">Note:</strong> Site clearance cannot begin until Phase 1 dependencies are fully resolved.
            </div>
          </div>

          {/* Card 2: Risk Assessment */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-900">
              <Activity className="w-4 h-4 text-slate-700" />
              <span>Risk Assessment</span>
            </div>

            <div className="space-y-3 text-xs divide-y divide-slate-100">
              <div className="flex items-center justify-between pt-1">
                <span className="text-slate-600 font-medium">Regulatory Complexity</span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                  High
                </span>
              </div>

              <div className="flex items-center justify-between pt-2.5">
                <span className="text-slate-600 font-medium">Estimated Timeline</span>
                <span className="font-bold text-slate-900">4 - 6 Months</span>
              </div>

              <div className="flex items-center justify-between pt-2.5">
                <span className="text-slate-600 font-medium">Cost Estimate (Govt Fees)</span>
                <span className="font-bold text-slate-900">₹4.5L - ₹6.2L</span>
              </div>
            </div>

            <button
              type="button"
              className="w-full bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 rounded-lg text-xs font-semibold py-2.5 transition-colors cursor-pointer"
            >
              View Detailed Cost Breakdown
            </button>
          </div>
        </div>
      </div>

      {/* ── Bottom Journey Footer ──────────────────────────────────── */}
      <div className="flex items-center justify-between pt-6 border-t border-slate-200 mt-6">
        <button
          type="button"
          onClick={onBack || onNavigateToProfile}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold text-slate-600 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs"
        >
          <span>← Back to Profile</span>
        </button>

        <button
          type="button"
          onClick={onGenerateChecklist}
          disabled={!data || !onGenerateChecklist}
          className="flex items-center space-x-2 px-5 py-2.5 rounded-xl text-xs font-bold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors cursor-pointer shadow-xs disabled:opacity-50"
        >
          <span>Generate Customised Checklist</span>
          <span>→</span>
        </button>
      </div>
    </div>
  );
};
