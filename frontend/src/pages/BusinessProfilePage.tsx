import React, { useState, useMemo } from "react";
import {
  Building2,
  MapPin,
  ChevronDown,
  Scale,
  AlertTriangle,
  FlaskConical,
  Wrench,
  Settings,
  ArrowRight,
  Zap,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import {
  createOrGetBusiness,
  submitBusinessProfile,
  identifyApprovals,
  type ApprovalIdentificationResult,
} from "../api/client";

interface BusinessProfilePageProps {
  onIdentified?: (
    result: ApprovalIdentificationResult,
    profileContext: {
      industry: string;
      locationState: string;
      projectSize: string;
      investment: string;
      businessActivity: string;
      hazardousMaterials: boolean;
      operationalStage: string;
    }
  ) => void;
}

export const BusinessProfilePage: React.FC<BusinessProfilePageProps> = ({
  onIdentified,
}) => {
  // Form State
  const [industry, setIndustry] = useState<string>("chemical");
  const [locationState, setLocationState] = useState<string>("Tamil Nadu");
  const [businessActivity, setBusinessActivity] = useState<string>(
    "Active pharmaceutical intermediate synthesis and bulk chemicals manufacturing"
  );
  const [projectSize, setProjectSize] = useState<string>("small"); // 'small' | 'medium' | 'large'
  const [investment, setInvestment] = useState<string>("50000000"); // INR 5 Cr
  const [hazardousMaterials, setHazardousMaterials] = useState<boolean>(true);
  const [operationalStage, setOperationalStage] = useState<string>("pre-construction"); // 'pre-construction' (Pre-Establishment) | 'pre-operation' (Pre-Operation)

  // Feedback States
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successResult, setSuccessResult] = useState<ApprovalIdentificationResult | null>(null);
  const [draftSaved, setDraftSaved] = useState<boolean>(false);

  // Dynamic Data Completeness Calculator
  const completeness = useMemo(() => {
    let score = 0;
    if (industry) score += 18;
    if (locationState) score += 18;
    if (businessActivity.trim().length > 5) score += 16;
    if (projectSize) score += 16;
    if (investment && Number(investment) > 0) score += 16;
    if (operationalStage) score += 16;
    return Math.min(score, 100);
  }, [industry, locationState, businessActivity, projectSize, investment, operationalStage]);

  // Format currency helper
  const formattedInvestment = useMemo(() => {
    if (!investment) return "";
    const num = Number(investment);
    if (isNaN(num)) return investment;
    return new Intl.NumberFormat("en-IN").format(num);
  }, [investment]);

  // Form submission handler
  const handleIdentifyApprovals = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setErrorMessage(null);
    setSuccessResult(null);
    setDraftSaved(false);

    if (!industry || !locationState || !businessActivity.trim()) {
      setErrorMessage("Please complete all required General Details fields.");
      return;
    }

    setIsLoading(true);
    try {
      // 1. Create or get business record
      const business = await createOrGetBusiness({
        name: "Coromandel Advanced Organics Ltd",
        legal_name: "Coromandel Advanced Organics Private Limited",
        contact_email: "compliance@coromandel-organics.in",
        contact_phone: "+91-44-24567890",
      });

      // 2. Submit Business Profile
      const profile = await submitBusinessProfile({
        business_id: business.id,
        industry,
        location_state: locationState,
        project_size: projectSize,
        investment: Number(investment) || 50000000,
        business_activity: businessActivity,
        hazardous_materials: hazardousMaterials,
        operational_stage: operationalStage,
      });

      // 3. Trigger approval identification via deterministic rule engine
      const approvalsData = await identifyApprovals(business.id, profile.id);
      setSuccessResult(approvalsData);

      if (onIdentified) {
        onIdentified(approvalsData, {
          industry,
          locationState,
          projectSize,
          investment,
          businessActivity,
          hazardousMaterials,
          operationalStage,
        });
      }
    } catch (err: any) {
      setErrorMessage(err.message || "Failed to identify approvals. Please verify backend connection.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveDraft = async () => {
    setDraftSaved(false);
    setErrorMessage(null);
    setIsLoading(true);
    try {
      const business = await createOrGetBusiness({
        name: "Coromandel Advanced Organics Ltd",
        contact_email: "compliance@coromandel-organics.in",
      });
      await submitBusinessProfile({
        business_id: business.id,
        industry,
        location_state: locationState,
        project_size: projectSize,
        investment: Number(investment) || 50000000,
        business_activity: businessActivity,
        hazardous_materials: hazardousMaterials,
        operational_stage: operationalStage,
      });
      setDraftSaved(true);
    } catch (err: any) {
      setErrorMessage(err.message || "Could not save draft.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Page Action Toolbar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">
            Business Profile
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Define your project parameters to identify applicable regulatory approvals.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <button
            type="button"
            onClick={handleSaveDraft}
            disabled={isLoading}
            className="px-4 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-slate-200 hover:bg-slate-300 transition-colors disabled:opacity-50 cursor-pointer"
          >
            {isLoading && draftSaved ? "Saving..." : "Save Draft"}
          </button>
          <button
            type="button"
            onClick={() => handleIdentifyApprovals()}
            disabled={isLoading}
            className="px-4 py-2 rounded-lg text-xs font-semibold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors flex items-center space-x-2 shadow-xs disabled:opacity-50 cursor-pointer"
          >
            {isLoading && !draftSaved ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Processing...</span>
              </>
            ) : (
              <>
                <span>Identify Approvals</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </>
            )}
          </button>
        </div>
      </div>

      {/* Draft Notification Banner */}
      {draftSaved && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl p-3 text-xs flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>Business profile draft saved successfully.</span>
        </div>
      )}

      {/* Error Banner */}
      {errorMessage && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl p-3 text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Main Form & Guidance Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Form Cards (~68%) */}
        <div className="lg:col-span-8 space-y-6">
          {/* Card 1: General Details */}
          <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#1B3252] p-6 shadow-xs space-y-5">
            <div className="flex items-center space-x-2.5">
              <Building2 className="w-4 h-4 text-slate-700" />
              <h2 className="text-sm font-bold text-slate-900">
                General Details
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* Industry / Sector */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Industry / Sector
                </label>
                <div className="relative">
                  <select
                    value={industry}
                    onChange={(e) => setIndustry(e.target.value)}
                    className="w-full bg-[#F1F5F9] border border-transparent focus:border-slate-400 focus:bg-white rounded-lg px-3 py-2 text-xs text-slate-800 appearance-none pr-8 transition-colors outline-none cursor-pointer"
                  >
                    <option value="">Select industry sector...</option>
                    <option value="chemical">Chemical & Petrochemical</option>
                    <option value="pharmaceutical">Pharmaceuticals & Bulk Drugs</option>
                    <option value="manufacturing">General Manufacturing</option>
                    <option value="textiles">Textiles & Dyeing</option>
                    <option value="food_processing">Food Processing</option>
                  </select>
                  <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-3 pointer-events-none" />
                </div>
              </div>

              {/* Location / State */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Location / State
                </label>
                <div className="relative">
                  <select
                    value={locationState}
                    onChange={(e) => setLocationState(e.target.value)}
                    className="w-full bg-[#F1F5F9] border border-transparent focus:border-slate-400 focus:bg-white rounded-lg px-3 py-2 text-xs text-slate-800 appearance-none pr-8 transition-colors outline-none cursor-pointer"
                  >
                    <option value="">Select project location...</option>
                    <option value="Tamil Nadu">Tamil Nadu</option>
                    <option value="Maharashtra">Maharashtra</option>
                    <option value="Gujarat">Gujarat</option>
                    <option value="Karnataka">Karnataka</option>
                    <option value="Andhra Pradesh">Andhra Pradesh</option>
                  </select>
                  <MapPin className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-3 pointer-events-none" />
                </div>
              </div>
            </div>

            {/* Business Activity Description */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">
                Business Activity Description
              </label>
              <textarea
                rows={3}
                value={businessActivity}
                onChange={(e) => setBusinessActivity(e.target.value)}
                placeholder="Provide a brief description of the core manufacturing or service activities..."
                className="w-full bg-[#F1F5F9] border border-transparent focus:border-slate-400 focus:bg-white rounded-lg p-3 text-xs text-slate-800 transition-colors outline-none resize-none"
              />
            </div>
          </div>

          {/* Card 2: Scale & Investment */}
          <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#22C55E] p-6 shadow-xs space-y-5">
            <div className="flex items-center space-x-2.5">
              <Scale className="w-4 h-4 text-slate-700" />
              <h2 className="text-sm font-bold text-slate-900">
                Scale & Investment
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-12 gap-5 items-end">
              {/* Project Size (3 segment cards) */}
              <div className="sm:col-span-7 space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Project Size
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { id: "small", label: "Small", subtext: "MSME" },
                    { id: "medium", label: "Medium", subtext: "Tier 2" },
                    { id: "large", label: "Large", subtext: "Enterprise" },
                  ].map((size) => {
                    const isSelected = projectSize === size.id;
                    return (
                      <button
                        key={size.id}
                        type="button"
                        onClick={() => setProjectSize(size.id)}
                        className={`p-2.5 rounded-lg text-center transition-all cursor-pointer ${
                          isSelected
                            ? "border-2 border-[#162B4D] bg-[#F8FAFC] shadow-xs"
                            : "bg-[#F1F5F9] border border-transparent hover:bg-slate-200/70"
                        }`}
                      >
                        <div
                          className={`text-xs font-bold ${
                            isSelected ? "text-slate-900" : "text-slate-700"
                          }`}
                        >
                          {size.label}
                        </div>
                        <div className="text-[10px] text-slate-400 font-medium">
                          {size.subtext}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Investment Amount (INR) */}
              <div className="sm:col-span-5 space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Investment Amount (INR)
                </label>
                <div className="relative">
                  <span className="absolute left-3 top-2 text-xs font-semibold text-slate-500">
                    ₹
                  </span>
                  <input
                    type="text"
                    value={formattedInvestment}
                    onChange={(e) => {
                      const raw = e.target.value.replace(/[^0-9]/g, "");
                      setInvestment(raw);
                    }}
                    placeholder="e.g. 5,00,00,000"
                    className="w-full bg-[#F1F5F9] border border-transparent focus:border-slate-400 focus:bg-white rounded-lg pl-7 pr-3 py-2 text-xs text-slate-800 transition-colors outline-none font-medium"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Card 3: Operational Risk Factors */}
          <div className="bg-white rounded-xl border border-slate-200 border-l-4 border-l-[#92400E] p-6 shadow-xs space-y-5">
            <div className="flex items-center space-x-2.5">
              <AlertTriangle className="w-4 h-4 text-slate-700" />
              <h2 className="text-sm font-bold text-slate-900">
                Operational Risk Factors
              </h2>
            </div>

            {/* Hazardous Materials Handling (Peach/Rose container) */}
            <div className="bg-[#FEF2F2] border border-rose-100 rounded-xl p-4 flex items-center justify-between gap-4">
              <div className="flex items-start space-x-3.5">
                <div className="w-7 h-7 rounded-lg bg-rose-100/90 text-rose-600 flex items-center justify-center shrink-0 mt-0.5">
                  <FlaskConical className="w-4 h-4" />
                </div>
                <div className="space-y-0.5">
                  <div className="text-xs font-bold text-slate-900">
                    Hazardous Materials Handling
                  </div>
                  <p className="text-[11px] text-slate-600 leading-relaxed max-w-lg">
                    Does the project involve the storage, handling, or processing of chemicals,
                    heavy metals, or toxic substances listed under environmental regulations?
                  </p>
                </div>
              </div>

              {/* Toggle Switch */}
              <button
                type="button"
                onClick={() => setHazardousMaterials(!hazardousMaterials)}
                className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-hidden ${
                  hazardousMaterials ? "bg-[#162B4D]" : "bg-slate-300"
                }`}
              >
                <span
                  className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out ${
                    hazardousMaterials ? "translate-x-5" : "translate-x-0"
                  }`}
                />
              </button>
            </div>

            {/* Current Project Stage */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-700">
                Current Project Stage
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* Pre-Establishment */}
                <button
                  type="button"
                  onClick={() => setOperationalStage("pre-construction")}
                  className={`p-3.5 rounded-xl text-left flex items-start space-x-3 transition-all cursor-pointer ${
                    operationalStage === "pre-construction"
                      ? "border-2 border-[#162B4D] bg-[#F1F5F9] shadow-xs"
                      : "bg-[#F1F5F9] border border-transparent hover:bg-slate-200/60"
                  }`}
                >
                  <div className="w-6 h-6 rounded bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                    <Wrench className="w-3.5 h-3.5" />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-slate-900">
                      Pre-Establishment
                    </div>
                    <div className="text-[11px] text-slate-500 font-medium mt-0.5">
                      Planning & Land Acquisition
                    </div>
                  </div>
                </button>

                {/* Pre-Operation */}
                <button
                  type="button"
                  onClick={() => setOperationalStage("pre-operation")}
                  className={`p-3.5 rounded-xl text-left flex items-start space-x-3 transition-all cursor-pointer ${
                    operationalStage === "pre-operation"
                      ? "border-2 border-[#162B4D] bg-[#F1F5F9] shadow-xs"
                      : "bg-[#F1F5F9] border border-transparent hover:bg-slate-200/60"
                  }`}
                >
                  <div className="w-6 h-6 rounded bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                    <Settings className="w-3.5 h-3.5" />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-slate-900">
                      Pre-Operation
                    </div>
                    <div className="text-[11px] text-slate-500 font-medium mt-0.5">
                      Construction Complete, Pre-Launch
                    </div>
                  </div>
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Context & Guidance Cards (~32%) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Card 1: Ready to Analyze? */}
          <div className="bg-[#0D2347] rounded-xl p-5 text-white shadow-sm space-y-4">
            <div className="space-y-1.5">
              <h3 className="text-sm font-bold text-white">
                Ready to Analyze?
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Our intelligence engine will cross-reference your profile against 400+ regulatory datasets to generate a precise compliance checklist.
              </p>
            </div>

            <button
              type="button"
              onClick={() => handleIdentifyApprovals()}
              disabled={isLoading}
              className="w-full bg-white text-[#0D2347] hover:bg-slate-100 font-semibold text-xs py-2.5 px-4 rounded-lg flex items-center justify-center space-x-2 transition-colors shadow-xs cursor-pointer disabled:opacity-60"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Evaluating Rules...</span>
                </>
              ) : (
                <>
                  <span>Identify Approvals</span>
                  <Zap className="w-3.5 h-3.5 fill-[#0D2347]" />
                </>
              )}
            </button>
          </div>

          {/* Card 2: Profile Metrics */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-3.5">
            <div className="text-[11px] font-bold text-slate-400 tracking-wider uppercase">
              Profile Metrics
            </div>

            <div>
              <div className="flex items-center justify-between text-xs mb-1.5">
                <span className="font-semibold text-slate-700">Data Completeness</span>
                <span className="font-bold text-slate-900">{completeness}%</span>
              </div>
              <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                <div
                  className="bg-[#0D2347] h-full transition-all duration-300 rounded-full"
                  style={{ width: `${completeness}%` }}
                />
              </div>
            </div>

            <p className="text-[11px] text-slate-500 leading-normal">
              Complete the required fields to generate accurate regulatory intelligence.
            </p>
          </div>

          {/* Card 3: Location Context */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs relative group">
            {/* Map visual background */}
            <div
              className="h-32 w-full bg-cover bg-center opacity-70"
              style={{
                backgroundImage:
                  "url('https://images.unsplash.com/photo-1524661135-423995f22d0b?w=600&auto=format&fit=crop&q=80')",
              }}
            />
            <div className="p-4 bg-white/95 backdrop-blur-xs relative z-10 -mt-10 mx-3 mb-3 rounded-lg border border-slate-200/80 shadow-xs">
              <div className="text-[10px] font-bold text-[#1B3252] tracking-wider uppercase mb-0.5">
                Location Context
              </div>
              <div className="text-xs font-bold text-slate-900">
                {locationState ? `${locationState} State Regulations Active` : "Select state to load local regulations"}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Success Modal / Card displaying identified approvals from rule engine */}
      {successResult && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center shrink-0">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Regulatory Approvals Identified
                </h3>
                <p className="text-xs text-slate-500">
                  Evaluated {successResult.total_approvals} statutory approvals based on your business profile.
                </p>
              </div>
            </div>

            <div className="max-h-60 overflow-y-auto space-y-2 pr-1 divide-y divide-slate-100">
              {successResult.approvals.map((appr) => (
                <div key={appr.approval_id} className="pt-2 pb-1 flex items-start justify-between gap-3 text-xs">
                  <div>
                    <div className="font-semibold text-slate-800">{appr.approval_name}</div>
                    <div className="text-[11px] text-slate-500">{appr.authority?.name || "Statutory Authority"}</div>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                    Mandatory
                  </span>
                </div>
              ))}
            </div>

            <div className="flex justify-end space-x-3 pt-2">
              <button
                type="button"
                onClick={() => setSuccessResult(null)}
                className="px-4 py-2 text-xs font-semibold text-white bg-[#0E254A] hover:bg-[#162B4D] rounded-lg transition-colors cursor-pointer"
              >
                Close & View Profile
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
