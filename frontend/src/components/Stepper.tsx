import React from "react";

interface Step {
  num: number;
  label: string;
  pageId: string;
}

interface StepperProps {
  currentStep: number;
  onStepClick?: (pageId: string) => void;
}

export const Stepper: React.FC<StepperProps> = ({
  currentStep,
  onStepClick,
}) => {
  const steps: Step[] = [
    { num: 1, label: "Profile", pageId: "profile" },
    { num: 2, label: "Intel", pageId: "approvals" },
    { num: 3, label: "Checklist", pageId: "checklist" },
    { num: 4, label: "Validation", pageId: "documents" },
    { num: 5, label: "Tracking", pageId: "sla" },
    { num: 6, label: "Renewals", pageId: "renewals" },
  ];

  const progressPercentage =
    steps.length > 1
      ? Math.min(Math.max(((currentStep - 1) / (steps.length - 1)) * 100, 0), 100)
      : 0;

  return (
    <div className="bg-white rounded-xl p-4 sm:p-5 border border-slate-200 shadow-xs mb-6">
      <div className="relative flex items-center justify-between max-w-3xl mx-auto px-4 sm:px-8">
        {/* Connecting background line */}
        <div className="absolute left-8 right-8 top-3.5 h-[1.5px] bg-slate-200 z-0">
          <div
            className="h-full bg-[#162B4D] transition-all duration-300"
            style={{ width: `${progressPercentage}%` }}
          />
        </div>

        {steps.map((step) => {
          const isActive = currentStep === step.num;
          const isCompleted = currentStep > step.num;
          return (
            <button
              key={step.num}
              type="button"
              onClick={() => onStepClick && onStepClick(step.pageId)}
              className="relative z-10 flex flex-col items-center group cursor-pointer focus:outline-hidden"
            >
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold transition-all ${
                  isActive || isCompleted
                    ? "bg-[#162B4D] text-white shadow-xs"
                    : "bg-slate-100 text-slate-500 border border-slate-200 hover:bg-slate-200"
                }`}
              >
                {step.num}
              </div>
              <span
                className={`mt-1.5 text-[11px] sm:text-xs font-medium transition-colors ${
                  isActive
                    ? "text-slate-900 font-semibold"
                    : isCompleted
                    ? "text-slate-700 font-medium"
                    : "text-slate-400"
                }`}
              >
                {step.label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
