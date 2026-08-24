import React, { useEffect, useRef } from 'react';
import { 
  Terminal, 
  CheckCircle2, 
  AlertCircle, 
  X, 
  Play, 
  RefreshCw,
  Eye,
  ShieldCheck
} from 'lucide-react';
import { ExecutionLogEvent } from '../types';

interface LiveExecutionModalProps {
  isOpen: boolean;
  onClose: () => void;
  logs: string[];
  currentStep: number;
  totalSteps: number;
  status: string; // 'running' | 'completed' | 'failed'
  error?: string;
  screenshotPath?: string;
}

export const LiveExecutionModal: React.FC<LiveExecutionModalProps> = ({
  isOpen,
  onClose,
  logs,
  currentStep,
  totalSteps,
  status,
  error,
  screenshotPath
}) => {
  const terminalEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  if (!isOpen) return null;

  const progressPercent = totalSteps > 0 ? Math.round((currentStep / totalSteps) * 100) : 0;

  // Detect if guardian mode is active from the log stream
  const isGuardianActive = logs.some(l => l.includes('[Guardian Mode]')) && 
    !logs.some(l => l.includes('[Guardian Complete]'));

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-3xl bg-[#0d131f] border border-slate-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[85vh]">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/80 px-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/30 flex items-center justify-center text-blue-400">
              {status === 'running' ? (
                <RefreshCw className="w-4 h-4 animate-spin text-blue-400" />
              ) : status === 'completed' ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <AlertCircle className="w-4 h-4 text-red-400" />
              )}
            </div>
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <span>Autonomous ERP Entry Execution</span>
                <span className="uppercase text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/30">
                  {status}
                </span>
              </h3>
              <p className="text-xs text-slate-400">Automating Windows UI controls in real-time</p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Progress Bar */}
        <div className="px-6 py-4 bg-slate-950/50 border-b border-slate-800/80 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold">
            <span className="text-slate-300">
              Progress: Step {currentStep} of {totalSteps}
            </span>
            <span className="text-blue-400 font-mono">{progressPercent}%</span>
          </div>
          <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden border border-slate-800">
            <div
              className={`h-full transition-all duration-300 ${
                status === 'failed'
                  ? 'bg-red-500'
                  : status === 'completed'
                  ? 'bg-emerald-500'
                  : 'bg-gradient-to-r from-blue-500 to-indigo-500'
              }`}
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        {/* Guardian Mode Indicator */}
        {isGuardianActive && (
          <div className="px-6 py-3 bg-cyan-950/40 border-b border-cyan-800/40 flex items-center gap-3">
            <div className="w-6 h-6 rounded-full bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center animate-pulse">
              <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
            </div>
            <div>
              <span className="text-xs font-bold text-cyan-300">Guardian Mode Active</span>
              <span className="text-[10px] text-cyan-500 ml-2">Monitoring screen for tampering...</span>
            </div>
          </div>
        )}

        {/* Terminal Log Console */}
        <div className="flex-1 p-4 bg-[#070a10] overflow-y-auto font-mono text-xs text-slate-300 space-y-1 select-text">
          <div className="flex items-center gap-2 text-slate-500 pb-2 mb-2 border-b border-slate-800/80">
            <Terminal className="w-3.5 h-3.5 text-blue-400" />
            <span>JunoAgent RPA Engine Log Stream</span>
          </div>

          {logs.map((log, index) => {
            const isError = log.includes('ERROR') || log.includes('failed') || log.includes('TAMPERING DETECTED');
            const isSuccess = log.includes('successfully') || log.includes('Completed') || log.includes('[Guardian Complete]');
            const isGuardian = log.includes('[Guardian]') || log.includes('Guardian Mode');
            return (
              <div
                key={index}
                className={`py-0.5 leading-relaxed ${
                  isError
                    ? 'text-red-400 font-medium'
                    : isSuccess
                    ? 'text-emerald-400 font-medium'
                    : isGuardian
                    ? 'text-cyan-400'
                    : 'text-slate-300'
                }`}
              >
                {log}
              </div>
            );
          })}
          <div ref={terminalEndRef} />
        </div>

        {/* Error Screenshot if available */}
        {screenshotPath && (
          <div className="p-4 bg-red-950/20 border-t border-red-900/40 flex items-center justify-between">
            <div className="text-xs text-red-300">An error occurred during UI automation execution.</div>
            <a
              href={`/screenshots/${screenshotPath.split(/[\\/]/).pop()}`}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-1.5 text-xs text-red-400 hover:text-red-300 font-medium underline"
            >
              <Eye className="w-3.5 h-3.5" /> View Error Screenshot
            </a>
          </div>
        )}

        {/* Footer */}
        <div className="p-4 bg-slate-900/60 border-t border-slate-800 flex items-center justify-end px-6">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
