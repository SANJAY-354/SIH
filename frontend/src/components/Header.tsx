import React from "react";
import { ShieldCheck } from "lucide-react";

export const Header: React.FC = () => {
  return (
    <header className="w-full bg-[#162B4D] text-white px-6 py-3 flex items-center justify-between shadow-sm sticky top-0 z-30">
      {/* Brand */}
      <div className="flex items-center space-x-3">
        <div className="w-7 h-7 bg-white/10 rounded flex items-center justify-center border border-white/20">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
        </div>
        <span className="font-semibold text-base tracking-tight text-white">
          Regulix Intelligence
        </span>
      </div>

      {/* Utility Nav & User Profile */}
      <div className="flex items-center space-x-6 text-xs text-slate-300">
        <nav className="flex items-center space-x-5">
          <a href="#support" className="hover:text-white transition-colors">
            Support
          </a>
          <a href="#directory" className="hover:text-white transition-colors">
            Directory
          </a>
        </nav>

        <div className="h-4 w-[1px] bg-slate-600/70" />

        <div className="flex items-center space-x-3">
          <div className="text-right leading-tight">
            <div className="font-medium text-white text-xs">Aravind Kumar</div>
            <div className="text-[10px] text-slate-400">Compliance Officer</div>
          </div>
          <div className="w-8 h-8 rounded-full bg-slate-600 border border-slate-500 overflow-hidden flex items-center justify-center">
            <img
              src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&auto=format&fit=crop&q=80"
              alt="Aravind Kumar"
              className="w-full h-full object-cover"
              onError={(e) => {
                // fallback if image doesn't load
                (e.target as HTMLElement).style.display = "none";
              }}
            />
          </div>
        </div>
      </div>
    </header>
  );
};
