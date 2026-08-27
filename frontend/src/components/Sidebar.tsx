import React from "react";
import {
  Building2,
  Compass,
  ListChecks,
  ShieldCheck,
  Activity,
  RefreshCw,
} from "lucide-react";

interface SidebarProps {
  activePage: string;
  onSelectPage: (pageId: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onSelectPage,
}) => {
  const navItems = [
    {
      id: "profile",
      label: "Business Profile",
      icon: <Building2 className="w-4 h-4" />,
    },
    {
      id: "approvals",
      label: "Approval Intel",
      icon: <Compass className="w-4 h-4" />,
    },
    {
      id: "checklist",
      label: "Checklist",
      icon: <ListChecks className="w-4 h-4" />,
    },
    {
      id: "documents",
      label: "Doc Validation",
      icon: <ShieldCheck className="w-4 h-4" />,
    },
    {
      id: "sla",
      label: "SLA Tracking",
      icon: <Activity className="w-4 h-4" />,
    },
    {
      id: "renewals",
      label: "Renewals",
      icon: <RefreshCw className="w-4 h-4" />,
    },
  ];

  return (
    <aside className="w-56 bg-white border-r border-slate-200 flex flex-col justify-between p-4 min-h-[calc(100vh-53px)] shrink-0">
      <div>
        <div className="text-[11px] font-bold text-slate-400 tracking-wider uppercase mb-3 px-2">
          Project Lifecycle
        </div>

        <nav className="space-y-1">
          {navItems.map((item) => {
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectPage(item.id)}
                className={`w-full flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                  isActive
                    ? "bg-[#C4F5A2] text-emerald-950 font-semibold shadow-xs"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                }`}
              >
                <span
                  className={
                    isActive ? "text-emerald-900" : "text-slate-400"
                  }
                >
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Compliance Score Card */}
      <div className="mt-8 bg-[#1B3252] rounded-xl p-4 text-white shadow-xs">
        <div className="text-[11px] text-slate-300 font-medium mb-1">
          Compliance Score
        </div>
        <div className="flex items-baseline space-x-1.5">
          <span className="text-xl font-bold tracking-tight text-white">
            84%
          </span>
          <span className="text-xs text-slate-300 font-normal">Good</span>
        </div>
      </div>
    </aside>
  );
};
