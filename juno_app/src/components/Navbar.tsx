import React from 'react';
import { 
  Bot, 
  FileText, 
  Brain, 
  Settings as SettingsIcon, 
  RefreshCw, 
  Cpu, 
  CheckCircle2, 
  AlertCircle,
  Power,
  Loader2,
  Radio,
  Eye,
  Zap
} from 'lucide-react';

interface NavbarProps {
  ollamaStatus: boolean;
  ollamaModel: string;
  shadowStatus: { is_active: boolean; total_observed_sessions: number };
  onToggleShadow: () => void;
  onOpenSettings: () => void;
  onOllamaToggle: () => void;
  ollamaToggleLoading: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({
  ollamaStatus,
  ollamaModel,
  shadowStatus,
  onToggleShadow,
  onOpenSettings,
  onOllamaToggle,
  ollamaToggleLoading
}) => {
  return (
    <header className="h-16 border-b border-slate-800 bg-[#0d131f]/95 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30 select-none">
      {/* Brand Identity */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-600 via-blue-500 to-indigo-500 p-[1px] flex items-center justify-center shadow-lg shadow-cyan-500/20">
          <div className="w-full h-full bg-slate-950 rounded-[11px] flex items-center justify-center">
            <Bot className="w-5 h-5 text-cyan-400" />
          </div>
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-bold text-lg text-white tracking-tight">JunoAgent</span>
            <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
              Shadow Learner 3.0
            </span>
          </div>
          <p className="text-xs text-slate-400">Passive Observational Imitation Learning Hub</p>
        </div>
      </div>

      {/* Central Fleet Status Banner */}
      <div className="flex items-center gap-2 px-4 py-1.5 rounded-xl bg-slate-900/80 border border-slate-800 text-xs text-slate-300">
        <Brain className="w-4 h-4 text-cyan-400 animate-pulse" />
        <span>Passive Imitation Learning Active</span>
        {shadowStatus.total_observed_sessions > 0 && (
          <span className="px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 text-[10px] font-extrabold ml-1 border border-cyan-500/30">
            {shadowStatus.total_observed_sessions} entries learned
          </span>
        )}
      </div>

      {/* Status & Actions */}
      <div className="flex items-center gap-3">
        {/* Background Shadow Observer Live Toggle Badge */}
        <button
          onClick={onToggleShadow}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-medium transition cursor-pointer active:scale-95 ${
            shadowStatus.is_active
              ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-400 shadow-sm shadow-emerald-500/20'
              : 'bg-slate-900 border-slate-700 text-slate-400 hover:text-slate-200'
          }`}
          title={shadowStatus.is_active ? 'Shadow Observer is passively watching operator actions in background' : 'Click to start Shadow Observer'}
        >
          <span className="relative flex h-2.5 w-2.5">
            {shadowStatus.is_active && (
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            )}
            <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${shadowStatus.is_active ? 'bg-emerald-500' : 'bg-slate-500'}`}></span>
          </span>
          <span className="text-[11px] font-semibold">
            {shadowStatus.is_active ? 'Shadow Observer: Active' : 'Shadow Observer: Paused'}
          </span>
        </button>

        {/* Ollama Status Badge */}
        <button
          onClick={onOpenSettings}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs hover:bg-slate-800/80 transition-colors cursor-pointer"
          title="Click to manage Ollama settings"
        >
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          <span className="text-slate-300 font-medium text-[11px]">{ollamaModel || 'Local Ollama'}</span>
          {ollamaStatus ? (
            <span className="flex items-center gap-1 text-emerald-400 font-medium text-[10px]">
              <CheckCircle2 className="w-3 h-3" /> Ready
            </span>
          ) : (
            <span className="flex items-center gap-1 text-amber-400 font-medium text-[10px]">
              <AlertCircle className="w-3 h-3" /> Offline
            </span>
          )}
        </button>

        {/* Ollama Quick Power Toggle */}
        <button
          onClick={onOllamaToggle}
          disabled={ollamaToggleLoading}
          className={`p-2 rounded-lg border transition-all active:scale-95 disabled:opacity-60 ${
            ollamaStatus
              ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-400 hover:bg-emerald-900/50 hover:text-emerald-300'
              : 'bg-slate-900 border-slate-700 text-slate-400 hover:bg-amber-950/40 hover:border-amber-800/60 hover:text-amber-400'
          }`}
          title={ollamaStatus ? 'Stop Ollama' : 'Start Ollama'}
        >
          {ollamaToggleLoading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Power className="w-4 h-4" />
          )}
        </button>

        {/* Settings Button */}
        <button
          onClick={onOpenSettings}
          className="p-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-white border border-slate-800 transition"
          title="Settings"
        >
          <SettingsIcon className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
};
