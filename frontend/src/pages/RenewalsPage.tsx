import React, { useState } from "react";
import {
  Calendar,
  CheckCircle2,
  Clock,
  ArrowLeft,
  ArrowRight,
  ShieldCheck,
  Building,
  Sparkles,
} from "lucide-react";

interface RenewalsPageProps {
  businessId?: string;
  onBack?: () => void;
  onNavigateToProfile?: () => void;
}

interface RenewalItem {
  id: string;
  approvalName: string;
  authority: string;
  category: "ENVIRONMENT" | "SAFETY" | "OPERATIONAL" | "LABOUR";
  validFrom: string;
  validUntil: string;
  daysRemaining: number;
  frequency: string;
  status: "ACTIVE" | "EXPIRING_SOON" | "RENEWAL_DUE";
  feeEstimate: string;
}

export const RenewalsPage: React.FC<RenewalsPageProps> = ({
  onBack,
  onNavigateToProfile,
}) => {
  const [selectedFilter, setSelectedFilter] = useState<string>("ALL");

  const renewalItems: RenewalItem[] = [
    {
      id: "ren-1",
      approvalName: "Consent to Operate (CTO) - Air & Water",
      authority: "State Pollution Control Board (TNPCB)",
      category: "ENVIRONMENT",
      validFrom: "01 Jan 2026",
      validUntil: "31 Dec 2026",
      daysRemaining: 126,
      frequency: "Annual Renewal",
      status: "ACTIVE",
      feeEstimate: "₹45,000",
    },
    {
      id: "ren-2",
      approvalName: "Fire Safety Certificate / Final Fire NOC",
      authority: "Directorate of Fire and Rescue Services",
      category: "SAFETY",
      validFrom: "15 Mar 2024",
      validUntil: "14 Mar 2027",
      daysRemaining: 199,
      frequency: "3-Year Renewal",
      status: "ACTIVE",
      feeEstimate: "₹15,000",
    },
    {
      id: "ren-3",
      approvalName: "Hazardous Waste Management Authorization (Form 2)",
      authority: "State Pollution Control Board (TNPCB)",
      category: "ENVIRONMENT",
      validFrom: "10 Feb 2022",
      validUntil: "09 Feb 2027",
      daysRemaining: 165,
      frequency: "5-Year Renewal",
      status: "ACTIVE",
      feeEstimate: "₹25,000",
    },
    {
      id: "ren-4",
      approvalName: "Factory License Renewal under Factories Act, 1948",
      authority: "Directorate of Industrial Safety and Health (DISH)",
      category: "OPERATIONAL",
      validFrom: "01 Jan 2026",
      validUntil: "31 Dec 2026",
      daysRemaining: 45,
      frequency: "Annual Renewal",
      status: "EXPIRING_SOON",
      feeEstimate: "₹30,000",
    },
    {
      id: "ren-5",
      approvalName: "Boiler Registration & Annual Inspection Certificate",
      authority: "Boiler Inspectorate Department",
      category: "SAFETY",
      validFrom: "01 Jul 2025",
      validUntil: "30 Jun 2026",
      daysRemaining: 22,
      frequency: "Annual Inspection",
      status: "RENEWAL_DUE",
      feeEstimate: "₹12,000",
    },
  ];

  const filteredItems = renewalItems.filter((item) => {
    if (selectedFilter === "ALL") return true;
    if (selectedFilter === "DUE") return item.status === "RENEWAL_DUE" || item.status === "EXPIRING_SOON";
    if (selectedFilter === "ACTIVE") return item.status === "ACTIVE";
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Top Header & Back Breadcrumb */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          {onBack && (
            <button
              type="button"
              onClick={onBack}
              className="text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center space-x-1.5 mb-1 cursor-pointer"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Application Tracking</span>
            </button>
          )}
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">
            Compliance & Renewals Management
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Monitor statutory license expiration dates, recurring renewals, and periodic inspection obligations.
          </p>
        </div>

        <div className="flex items-center space-x-2 bg-emerald-50 text-emerald-800 px-3.5 py-1.5 rounded-full text-xs font-semibold border border-emerald-200 shadow-xs self-start sm:self-auto">
          <ShieldCheck className="w-4 h-4 text-emerald-600" />
          <span>All Statutory Licences Monitored</span>
        </div>
      </div>

      {/* Overview Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Active Licences</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-[#162B4D] flex items-center justify-center">
              <Building className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">5</div>
          <span className="text-[11px] text-emerald-600 font-medium">100% in compliance portfolio</span>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Upcoming Renewals (&lt;90d)</span>
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
              <Clock className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-amber-600 mt-2">2</div>
          <span className="text-[11px] text-amber-700 font-medium">Action recommended</span>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Compliance Health</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">84%</div>
          <span className="text-[11px] text-emerald-600 font-medium">Good standing</span>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Est. Govt Fees (Annual)</span>
            <div className="w-8 h-8 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">₹1.42L</div>
          <span className="text-[11px] text-slate-500 font-medium">Across all renewals</span>
        </div>
      </div>

      {/* Main Renewals Table Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2 border-b border-slate-100">
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              Statutory Licences & Recurring Obligations
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Automated reminders trigger 90, 60, and 30 days prior to expiry.
            </p>
          </div>

          <div className="flex items-center space-x-2 self-start sm:self-auto">
            <button
              type="button"
              onClick={() => setSelectedFilter("ALL")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
                selectedFilter === "ALL"
                  ? "bg-[#0E254A] text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              All (5)
            </button>
            <button
              type="button"
              onClick={() => setSelectedFilter("DUE")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
                selectedFilter === "DUE"
                  ? "bg-[#0E254A] text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              Due Soon (2)
            </button>
            <button
              type="button"
              onClick={() => setSelectedFilter("ACTIVE")}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
                selectedFilter === "ACTIVE"
                  ? "bg-[#0E254A] text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              Active (3)
            </button>
          </div>
        </div>

        {/* List of Renewal Cards */}
        <div className="space-y-3">
          {filteredItems.map((item) => {
            const isDue = item.status === "RENEWAL_DUE";
            const isSoon = item.status === "EXPIRING_SOON";

            return (
              <div
                key={item.id}
                className={`border rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4 transition-all ${
                  isDue
                    ? "bg-[#FEF2F2]/40 border-rose-200"
                    : isSoon
                    ? "bg-[#FFFBEB]/40 border-amber-200"
                    : "bg-white border-slate-200 hover:border-slate-300"
                }`}
              >
                {/* Left: Licence & Authority info */}
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center space-x-2 flex-wrap">
                    <span className="text-xs font-bold text-slate-900">
                      {item.approvalName}
                    </span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-600 uppercase">
                      {item.frequency}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Authority: <strong className="text-slate-700 font-medium">{item.authority}</strong>
                  </div>
                  <div className="text-[11px] text-slate-500 flex items-center space-x-3 pt-0.5">
                    <span className="flex items-center space-x-1">
                      <Calendar className="w-3 h-3 text-slate-400" />
                      <span>Valid until: <strong>{item.validUntil}</strong></span>
                    </span>
                    <span>·</span>
                    <span>Fee: <strong>{item.feeEstimate}</strong></span>
                  </div>
                </div>

                {/* Right: Status Pill & Action button */}
                <div className="flex items-center space-x-3 shrink-0 self-end md:self-center">
                  <div className="text-right mr-2 hidden sm:block">
                    <div
                      className={`text-xs font-bold ${
                        isDue ? "text-rose-700" : isSoon ? "text-amber-700" : "text-emerald-700"
                      }`}
                    >
                      {item.daysRemaining} Days Remaining
                    </div>
                    <div className="text-[10px] text-slate-400">
                      {isDue ? "Immediate Action" : isSoon ? "Window Open" : "Standard Period"}
                    </div>
                  </div>

                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      isDue
                        ? "bg-rose-100 text-rose-700"
                        : isSoon
                        ? "bg-amber-100 text-amber-800"
                        : "bg-emerald-100 text-emerald-800"
                    }`}
                  >
                    {isDue ? "Renewal Due" : isSoon ? "Expiring Soon" : "Active"}
                  </span>

                  <button
                    type="button"
                    className="px-3.5 py-2 rounded-lg text-xs font-semibold bg-[#0E254A] hover:bg-[#162B4D] text-white transition-colors cursor-pointer shadow-xs"
                  >
                    Initiate Renewal
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Bottom Sticky Journey Navigation Footer */}
      <div className="flex items-center justify-between pt-6 border-t border-slate-200 mt-2">
        <button
          type="button"
          onClick={onBack}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold text-slate-600 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer shadow-xs"
        >
          <span>← Back to SLA Tracking</span>
        </button>

        <button
          type="button"
          onClick={onNavigateToProfile}
          className="flex items-center space-x-2 px-5 py-2.5 rounded-xl text-xs font-bold text-white bg-[#0E254A] hover:bg-[#162B4D] transition-colors cursor-pointer shadow-xs"
        >
          <span>Start New Project Profile</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
