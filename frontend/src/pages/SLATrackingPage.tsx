import React, { useState, useEffect } from "react";
import {
  CheckCircle2,
  Search,
  LayoutGrid,
  ShieldCheck,
  Clock,
  AlertTriangle,
  TrendingUp,
  Lightbulb,
  RefreshCw,
  UploadCloud,
  ChevronRight,
  Loader2,
  Activity,
  BarChart3,
  Info,
} from "lucide-react";
import {
  createApplication,
  submitApplication,
  getApplication,
  getApplicationTimeline,
  getApplicationSLA,
  getApplicationRisk,
  type ApplicationResponse,
  type ApplicationTimelineResponse,
  type SLAMonitoringResponse,
  type RiskAssessmentResponse,
  type ApplicationState,
} from "../api/client";

interface SLATrackingPageProps {
  businessId: string;
  approvalId?: string;
  approvalName?: string;
  checklistId?: string;
  existingApplication?: ApplicationResponse | null;
  onApplicationCreated?: (app: ApplicationResponse) => void;
  onNavigateToDocValidation?: () => void;
  onBack?: () => void;
  onProceedToRenewals?: () => void;
}

// ── Status → step index map for the progress stepper ────────────────────────
const STATUS_STEP_MAP: Partial<Record<ApplicationState, number>> = {
  DRAFT: 0,
  SUBMITTED: 0,
  DOCUMENT_REVIEW: 1,
  DEPARTMENT_REVIEW: 1,
  QUERY_RAISED: 1,
  QUERY_RESPONDED: 1,
  INSPECTION_PENDING: 2,
  INSPECTION_COMPLETED: 2,
  APPROVAL_PENDING: 3,
  APPROVED: 3,
  REJECTED: 3,
  CLOSED: 3,
};

const STATUS_LABEL: Partial<Record<ApplicationState, string>> = {
  DRAFT: "Draft",
  SUBMITTED: "Submitted",
  DOCUMENT_REVIEW: "In Scrutiny",
  DEPARTMENT_REVIEW: "In Scrutiny",
  QUERY_RAISED: "Query Raised",
  QUERY_RESPONDED: "Query Responded",
  INSPECTION_PENDING: "Inspection",
  INSPECTION_COMPLETED: "Inspection Done",
  APPROVAL_PENDING: "Approval Pending",
  APPROVED: "Approved",
  REJECTED: "Rejected",
  CLOSED: "Closed",
};

const SLA_BAR_COLORS: Record<string, string> = {
  ON_TIME: "bg-[#162B4D]",
  APPROACHING: "bg-[#B45309]",
  BREACHED: "bg-[#991B1B]",
};

const RISK_BG: Record<string, string> = {
  LOW: "bg-[#DCFCE7] text-[#166534]",
  MEDIUM: "bg-[#FEF3C7] text-[#92400E]",
  HIGH: "bg-[#FEE2E2] text-[#991B1B]",
};

const RISK_BORDER: Record<string, string> = {
  LOW: "border-l-4 border-l-emerald-500",
  MEDIUM: "border-l-4 border-l-amber-500",
  HIGH: "border-l-4 border-l-rose-600",
};

const SLA_STATUS_LABEL: Record<string, string> = {
  ON_TIME: "On Time",
  APPROACHING: "Approaching Deadline",
  BREACHED: "SLA Breached",
};

// Historical bar chart mock heights simulating typical processing distribution
const HISTORICAL_BARS = [
  { label: "7d", height: 32 },
  { label: "14d", height: 52 },
  { label: "21d", height: 68 },
  { label: "30d", height: 92 },
];

export const SLATrackingPage: React.FC<SLATrackingPageProps> = ({
  businessId,
  approvalId,
  approvalName,
  checklistId,
  existingApplication = null,
  onApplicationCreated,
  onNavigateToDocValidation,
  onBack,
  onProceedToRenewals,
}) => {
  const [isInitializing, setIsInitializing] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [application, setApplication] = useState<ApplicationResponse | null>(existingApplication);
  const [timeline, setTimeline] = useState<ApplicationTimelineResponse | null>(null);
  const [sla, setSla] = useState<SLAMonitoringResponse | null>(null);
  const [risk, setRisk] = useState<RiskAssessmentResponse | null>(null);

  // ── Bootstrap: load data for existing application or create + submit a new one ──
  useEffect(() => {
    if (!businessId) return;

    const bootstrap = async () => {
      setIsInitializing(true);
      setErrorMessage(null);
      try {
        let currentApp = existingApplication;

        if (!currentApp && approvalId) {
          // Create application in DRAFT
          const app = await createApplication({
            business_id: businessId,
            approval_id: approvalId,
            checklist_id: checklistId,
            applicant_notes: "Regulatory compliance application via Regulix Intelligence portal",
          });

          // Advance to SUBMITTED
          currentApp = await submitApplication(app.id);
          if (onApplicationCreated) {
            onApplicationCreated(currentApp);
          }
        }

        if (currentApp) {
          setApplication(currentApp);

          // Load all tracking data in parallel
          const [tl, slaData, riskData] = await Promise.all([
            getApplicationTimeline(currentApp.id),
            getApplicationSLA(currentApp.id),
            getApplicationRisk(currentApp.id),
          ]);
          setTimeline(tl);
          setSla(slaData);
          setRisk(riskData);
        }
      } catch (err: any) {
        setErrorMessage(err.message || "Failed to initialize application tracking.");
      } finally {
        setIsInitializing(false);
      }
    };

    bootstrap();
  }, [businessId, approvalId, checklistId, existingApplication?.id]);

  const handleRefresh = async () => {
    if (!application) return;
    setIsLoading(true);
    try {
      const [app, tl, slaData, riskData] = await Promise.all([
        getApplication(application.id),
        getApplicationTimeline(application.id),
        getApplicationSLA(application.id),
        getApplicationRisk(application.id),
      ]);
      setApplication(app);
      setTimeline(tl);
      setSla(slaData);
      setRisk(riskData);
    } catch (err: any) {
      setErrorMessage(err.message || "Failed to refresh tracking data.");
    } finally {
      setIsLoading(false);
    }
  };

  // ── Loading Spinner ──────────────────────────────────────────────────────
  if (isInitializing) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <Loader2 className="w-10 h-10 text-[#162B4D] animate-spin" />
        <div>
          <h2 className="text-base font-bold text-slate-800">
            Initializing Application Tracking
          </h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Creating and submitting your statutory approval application, then loading SLA and risk metrics...
          </p>
        </div>
      </div>
    );
  }

  // ── Error State ─────────────────────────────────────────────────────────
  if (errorMessage && !application) {
    return (
      <div className="bg-white rounded-2xl border border-rose-200 p-10 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <div className="w-12 h-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">Application Tracking Unavailable</h2>
          <p className="text-xs text-rose-600 max-w-md mt-1">{errorMessage}</p>
          <p className="text-[11px] text-slate-400 max-w-md mt-1">
            Complete the Approval Intelligence and Checklist steps first to create a trackable application.
          </p>
        </div>
      </div>
    );
  }

  // ── Empty state: No application yet ────────────────────────────────────
  if (!application) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-16 shadow-xs flex flex-col items-center justify-center space-y-4 text-center">
        <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center">
          <Activity className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-base font-bold text-slate-800">No Application Tracked Yet</h2>
          <p className="text-xs text-slate-500 max-w-md mt-1">
            Complete the Approval Identification and Checklist steps to enable Application Tracking.
          </p>
        </div>
      </div>
    );
  }

  // ── Resolved data ───────────────────────────────────────────────────────
  const currentStepIdx = STATUS_STEP_MAP[application.status] ?? 0;
  const statusLabel = STATUS_LABEL[application.status] ?? application.status;

  const slaBarPct = sla ? Math.min(sla.elapsed_pct, 100) : 50;
  const slaBarClass = sla ? SLA_BAR_COLORS[sla.sla_status] || "bg-[#162B4D]" : "bg-[#162B4D]";

  const riskLevel = risk?.risk_level ?? "MEDIUM";
  const riskScore = risk?.risk_score ?? 0;

  const STEPS = [
    { label: "Submitted", icon: CheckCircle2 },
    { label: statusLabel, icon: Search },
    { label: "Inspection", icon: LayoutGrid },
    { label: "Approval", icon: ShieldCheck },
  ];

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">
            Application Tracking
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            {application.approval_name || approvalName || "Statutory Approval"} — ID:{" "}
            <span className="font-semibold text-slate-800">
              {application.application_number}
            </span>
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          disabled={isLoading}
          className="flex items-center space-x-2 px-3.5 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs self-start sm:self-auto disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Error Banner (non-fatal) */}
      {errorMessage && application && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl p-3.5 text-xs flex items-center space-x-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Section 1: Application Progress Stepper Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
        <div className="flex items-center justify-between mb-6">
          <div className="text-xs font-bold text-slate-400 tracking-wider uppercase">
            Application Progress
          </div>
          <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
            application.status === "APPROVED"
              ? "bg-emerald-100 text-emerald-700"
              : application.status === "REJECTED"
              ? "bg-rose-100 text-rose-700"
              : "bg-blue-100 text-blue-700"
          }`}>
            {statusLabel}
          </span>
        </div>

        {/* Horizontal Stepper */}
        <div className="relative">
          {/* Connecting Line */}
          <div className="absolute top-5 left-10 right-10 h-0.5 bg-slate-200 z-0" />
          <div
            className="absolute top-5 left-10 h-0.5 bg-[#162B4D] z-0 transition-all duration-700"
            style={{ width: `${Math.min((currentStepIdx / 3) * 100, 100)}%` }}
          />

          <div className="relative z-10 flex items-start justify-between">
            {STEPS.map((step, idx) => {
              const isDone = idx < currentStepIdx;
              const isActive = idx === currentStepIdx;
              const Icon = step.icon;

              return (
                <div key={step.label} className="flex flex-col items-center space-y-2 w-24">
                  <div
                    className={`w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all ${
                      isDone
                        ? "bg-[#162B4D] border-[#162B4D] text-white"
                        : isActive
                        ? "bg-[#162B4D] border-[#162B4D] text-white shadow-md"
                        : "bg-white border-slate-300 text-slate-400"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <span
                    className={`text-[11px] font-${isActive ? "bold" : "medium"} text-center leading-tight ${
                      isActive ? "text-[#162B4D]" : isDone ? "text-slate-700" : "text-slate-400"
                    }`}
                  >
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Department & Query/Inspection Status */}
        {(application.current_department_name || timeline?.events?.length) && (
          <div className="mt-6 pt-4 border-t border-slate-100 flex flex-wrap gap-4 text-xs">
            {application.current_department_name && (
              <div>
                <span className="text-slate-400 mr-1">Department:</span>
                <span className="font-semibold text-slate-800">
                  {application.current_department_name}
                </span>
              </div>
            )}
            {application.current_assigned_user && (
              <div>
                <span className="text-slate-400 mr-1">Assigned to:</span>
                <span className="font-semibold text-slate-800">
                  {application.current_assigned_user}
                </span>
              </div>
            )}
            {(application.status === "QUERY_RAISED" || application.status === "QUERY_RESPONDED") && (
              <div className="flex items-center space-x-1 text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200 text-[11px] font-semibold">
                <AlertTriangle className="w-3 h-3" />
                <span>Query {application.status === "QUERY_RAISED" ? "Raised" : "Responded"}</span>
              </div>
            )}
            {(application.status === "INSPECTION_PENDING" || application.status === "INSPECTION_COMPLETED") && (
              <div className="flex items-center space-x-1 text-blue-700 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-200 text-[11px] font-semibold">
                <ShieldCheck className="w-3 h-3" />
                <span>Inspection {application.status === "INSPECTION_COMPLETED" ? "Completed" : "Pending"}</span>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Main Content: Left Column (SLA + Timeline) and Right Column (Risk + Recommended Action) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: SLA Status Card + Timeline + Historical Chart (~67%) */}
        <div className="lg:col-span-8 space-y-6">
          {/* SLA Status Card */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900">SLA Status</h2>
                <p className="text-xs text-slate-500">
                  Statutory Timeline: {sla?.sla_days ?? 30} Days
                </p>
              </div>

              <div className="flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-slate-100 border border-slate-200 text-xs font-bold text-slate-800">
                <Clock className="w-3.5 h-3.5 text-slate-600" />
                <span>
                  Day {Math.round(sla?.elapsed_days ?? 15)} of {sla?.sla_days ?? 30}
                </span>
              </div>
            </div>

            {/* SLA bar */}
            {sla && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-[11px] text-slate-500">
                  <span>
                    Started:{" "}
                    {new Date(sla.submitted_at).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                    })}
                  </span>
                  <span>
                    Deadline:{" "}
                    {new Date(sla.deadline).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                    })}
                  </span>
                </div>

                {/* Track */}
                <div className="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ${slaBarClass}`}
                    style={{ width: `${slaBarPct}%` }}
                  />
                </div>

                <div className="text-center text-xs font-semibold text-slate-700">
                  {Math.ceil(sla.remaining_days)} Days Remaining
                </div>
              </div>
            )}

            {/* SLA Status Pill */}
            {sla && (
              <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                <div className="flex items-center space-x-2">
                  <div
                    className={`px-3 py-1 rounded-full text-[11px] font-bold ${
                      sla.sla_status === "ON_TIME"
                        ? "bg-emerald-100 text-emerald-700"
                        : sla.sla_status === "APPROACHING"
                        ? "bg-amber-100 text-amber-700"
                        : "bg-rose-100 text-rose-700"
                    }`}
                  >
                    {SLA_STATUS_LABEL[sla.sla_status]}
                  </div>
                  <span className="text-[11px] text-slate-500">
                    {Math.round(sla.elapsed_pct)}% elapsed
                  </span>
                </div>

                <div className="text-[10px] text-slate-400 italic text-right max-w-xs hidden sm:block">
                  ⚠ Demo prototype thresholds. Not official government SLA rules.
                </div>
              </div>
            )}
          </div>

          {/* Historical Processing Times Chart */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900 flex items-center space-x-2">
                <BarChart3 className="w-4 h-4 text-slate-500" />
                <span>Historical Processing Times</span>
              </h3>
              <p className="text-xs text-slate-500 mt-1">
                Average time to clear '{statusLabel}' stage for similar manufacturing licenses in this district.
              </p>
            </div>

            {/* Bar Chart (visual representation) */}
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-6">
              <div className="flex items-end justify-around h-28 gap-3">
                {HISTORICAL_BARS.map((bar, idx) => (
                  <div key={idx} className="flex flex-col items-center space-y-1 flex-1">
                    <div
                      className={`w-full rounded-t-md transition-all ${
                        idx === HISTORICAL_BARS.length - 1
                          ? "bg-[#162B4D]"
                          : "bg-slate-400/50"
                      }`}
                      style={{ height: `${bar.height}px` }}
                    />
                    <span className="text-[10px] text-slate-500 font-medium">{bar.label}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Timeline Events */}
          {timeline && timeline.events.length > 0 && (
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
              <h3 className="text-sm font-bold text-slate-900 flex items-center space-x-2">
                <Activity className="w-4 h-4 text-slate-500" />
                <span>Application Timeline</span>
                <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 text-[11px] font-semibold">
                  {timeline.total_events} events
                </span>
              </h3>

              <div className="relative space-y-0">
                {timeline.events.map((event, idx) => (
                  <div key={event.event_id} className="flex items-start space-x-4">
                    <div className="flex flex-col items-center">
                      <div className="w-2.5 h-2.5 rounded-full bg-[#162B4D] mt-1 shrink-0 z-10" />
                      {idx < timeline.events.length - 1 && (
                        <div className="w-0.5 h-full bg-slate-200 mt-1" style={{ minHeight: "28px" }} />
                      )}
                    </div>
                    <div className="pb-4 min-w-0">
                      <div className="text-xs font-bold text-slate-900">{event.title}</div>
                      {event.description && (
                        <div className="text-[11px] text-slate-500 mt-0.5">{event.description}</div>
                      )}
                      <div className="text-[10px] text-slate-400 mt-1">
                        {new Date(event.created_at).toLocaleString("en-IN", {
                          day: "numeric",
                          month: "short",
                          year: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}{" "}
                        · {event.actor}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: AI Risk Alert + Recommended Action (~33%) */}
        <div className="lg:col-span-4 space-y-5">
          {/* AI Risk Alert Card */}
          <div className={`bg-white rounded-2xl border border-slate-200 shadow-xs p-5 space-y-4 ${
            risk ? RISK_BORDER[risk.risk_level] : "border-l-4 border-l-amber-500"
          }`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                  riskLevel === "LOW"
                    ? "bg-emerald-100 text-emerald-600"
                    : riskLevel === "MEDIUM"
                    ? "bg-amber-100 text-amber-600"
                    : "bg-rose-100 text-rose-600"
                }`}>
                  <AlertTriangle className="w-4 h-4" />
                </div>
                <span className="text-xs font-bold text-slate-900">AI Risk Alert</span>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${RISK_BG[riskLevel]}`}>
                {riskLevel.charAt(0) + riskLevel.slice(1).toLowerCase()} Risk
              </span>
            </div>

            {risk && (
              <>
                <p className="text-xs text-slate-700 leading-relaxed">
                  Predictive models indicate a{" "}
                  <span className="font-bold">{riskScore}%</span> probability of SLA breach due to current conditions.
                </p>

                {/* Disclaimer */}
                <div className="flex items-start space-x-2 bg-amber-50 border border-amber-200 rounded-lg p-2.5">
                  <Info className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                  <p className="text-[10px] text-amber-700 leading-relaxed">
                    <span className="font-bold">Prototype Decision Support.</span>{" "}
                    This heuristic score is for demonstration only, not a statistically validated ML prediction.
                  </p>
                </div>

                {/* Contributing Factors */}
                {risk.contributing_factors.length > 0 && (
                  <div className="space-y-2 pt-1">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                      Contributing Factors
                    </div>
                    <div className="space-y-2">
                      {risk.contributing_factors.slice(0, 3).map((factor, idx) => (
                        <div key={idx} className="flex items-start space-x-2.5">
                          <div className="w-1 h-1 rounded-full bg-slate-400 shrink-0 mt-2" />
                          <div className="text-[11px] text-slate-700">
                            <span className="font-semibold">{factor.factor}</span>:{" "}
                            {factor.explanation}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Recommended Action Card */}
          <div className="bg-[#0E254A] rounded-2xl p-5 space-y-4 shadow-xs text-white">
            <div className="flex items-center space-x-2">
              <Lightbulb className="w-4 h-4 text-amber-300" />
              <h3 className="text-xs font-bold text-amber-300 uppercase tracking-wider">
                Recommended Action
              </h3>
            </div>

            <div className="space-y-2">
              {risk && risk.recommended_actions.length > 0 ? (
                risk.recommended_actions.slice(0, 2).map((action, idx) => (
                  <div key={idx} className="flex items-start space-x-2 text-xs text-blue-100/90 leading-relaxed">
                    <ChevronRight className="w-3.5 h-3.5 text-blue-300 shrink-0 mt-0.5" />
                    <span>{action}</span>
                  </div>
                ))
              ) : (
                <p className="text-xs text-blue-100/90 leading-relaxed">
                  Proactively submit the missing clarification for Annexure B to prevent an official 'Query' status which stops the SLA clock.
                </p>
              )}
            </div>

            {/* Upload Clarification Action */}
            <button
              type="button"
              onClick={onNavigateToDocValidation}
              className="w-full py-2.5 px-4 bg-white text-[#0E254A] rounded-xl text-xs font-bold flex items-center justify-center space-x-2 hover:bg-blue-50 transition-colors cursor-pointer shadow-xs"
            >
              <UploadCloud className="w-4 h-4" />
              <span>Upload Clarification</span>
            </button>
          </div>

          {/* SLA Note */}
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 space-y-1">
            <div className="flex items-center space-x-1.5 text-[11px] font-bold text-slate-600">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>Compliance Score Impact</span>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              Timely submission of clarification documents can improve your Compliance Score and reduce regulatory processing delays.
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
          <span>← Back to Customised Checklist</span>
        </button>

        <button
          type="button"
          onClick={onProceedToRenewals}
          className="flex items-center space-x-2 px-5 py-2.5 rounded-xl text-xs font-bold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors cursor-pointer shadow-xs"
        >
          <span>Proceed to Compliance & Renewals</span>
          <span>→</span>
        </button>
      </div>
    </div>
  );
};
