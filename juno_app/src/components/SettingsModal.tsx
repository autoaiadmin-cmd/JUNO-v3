import React, { useState } from 'react';
import { 
  X, 
  Settings as SettingsIcon, 
  Cpu, 
  Mail, 
  PlaySquare, 
  Save, 
  Check, 
  ExternalLink,
  ShieldAlert,
  Power,
  Download,
  Trash2,
  Loader2,
  CheckCircle2,
  AlertCircle,
  HardDrive,
  Zap
} from 'lucide-react';

interface OllamaPullProgress {
  model: string;
  status: string;
  progress: number;
  error?: string;
}

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  ollamaModels: string[];
  ollamaStatus: boolean;
  ollamaStarting: boolean;
  ollamaStopping: boolean;
  onOllamaStart: () => void;
  onOllamaStop: () => void;
  onOllamaPull: (modelName: string) => void;
  onOllamaDeleteModel: (modelName: string) => void;
  ollamaPullProgress: OllamaPullProgress | null;
}

const RECOMMENDED_MODELS = [
  { name: 'qwen2.5-vl:latest', label: 'Qwen 2.5 VL', desc: 'Multimodal Vision - Best for scanned invoices', size: '~4.7 GB' },
  { name: 'llama3.2-vision:latest', label: 'Llama 3.2 Vision', desc: 'Meta Vision model for documents', size: '~7.9 GB' },
  { name: 'llama3.3:latest', label: 'Llama 3.3', desc: 'Text & table extraction', size: '~4.7 GB' },
  { name: 'deepseek-r1:latest', label: 'DeepSeek R1', desc: 'Reasoning model', size: '~4.7 GB' },
  { name: 'gemma3:latest', label: 'Gemma 3', desc: 'Google lightweight model', size: '~3.3 GB' },
];

export const SettingsModal: React.FC<SettingsModalProps> = ({
  isOpen,
  onClose,
  ollamaModels,
  ollamaStatus,
  ollamaStarting,
  ollamaStopping,
  onOllamaStart,
  onOllamaStop,
  onOllamaPull,
  onOllamaDeleteModel,
  ollamaPullProgress
}) => {
  const [ollamaUrl, setOllamaUrl] = useState('http://127.0.0.1:11434');
  const [selectedModel, setSelectedModel] = useState('qwen2.5-vl:latest');
  const [gmailUser, setGmailUser] = useState('');
  const [gmailAppPassword, setGmailAppPassword] = useState('');
  const [actionDelay, setActionDelay] = useState(0.4);
  const [isSaved, setIsSaved] = useState(false);
  const [isLaunchingERP, setIsLaunchingERP] = useState(false);
  const [customPullModel, setCustomPullModel] = useState('');
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSave = () => {
    setIsSaved(true);
    setTimeout(() => {
      setIsSaved(false);
      onClose();
    }, 1200);
  };

  const handleLaunchMockERP = async () => {
    setIsLaunchingERP(true);
    try {
      await fetch('/api/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recipe_id: 'mock_dotnet_erp_purchase_entry'
        })
      });
    } catch (e) {
      console.error(e);
    } finally {
      setIsLaunchingERP(false);
    }
  };

  const handlePullCustom = () => {
    const model = customPullModel.trim();
    if (model) {
      onOllamaPull(model);
      setCustomPullModel('');
    }
  };

  const handleDeleteModel = (modelName: string) => {
    if (confirmDelete === modelName) {
      onOllamaDeleteModel(modelName);
      setConfirmDelete(null);
    } else {
      setConfirmDelete(modelName);
      setTimeout(() => setConfirmDelete(null), 3000);
    }
  };

  const isPulling = ollamaPullProgress && ollamaPullProgress.status !== 'success' && ollamaPullProgress.status !== 'error';

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-2xl bg-[#0d131f] border border-slate-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/80 px-6">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <SettingsIcon className="w-4 h-4 text-blue-400" />
            <span>JunoAgent Configuration & Settings</span>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6 overflow-y-auto flex-1">
          
          {/* ======= Section: Ollama AI Engine ======= */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-300 uppercase tracking-wider">
                <Cpu className="w-4 h-4 text-indigo-400" />
                <span>Ollama AI Engine</span>
              </div>
              {/* Live status indicator */}
              <div className="flex items-center gap-1.5">
                <div className={`w-2 h-2 rounded-full ${ollamaStatus ? 'bg-emerald-400 shadow-lg shadow-emerald-400/50 animate-pulse' : 'bg-slate-600'}`} />
                <span className={`text-[11px] font-semibold ${ollamaStatus ? 'text-emerald-400' : 'text-slate-500'}`}>
                  {ollamaStatus ? 'Running' : 'Stopped'}
                </span>
              </div>
            </div>

            {/* Start / Stop Control */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold text-white">Ollama Service Control</h4>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    {ollamaStatus 
                      ? 'Ollama is running and ready for AI document extraction.'
                      : 'Start the Ollama service to enable AI-powered invoice extraction.'}
                  </p>
                </div>
                <button
                  onClick={ollamaStatus ? onOllamaStop : onOllamaStart}
                  disabled={ollamaStarting || ollamaStopping}
                  className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold shadow-lg transition-all active:scale-95 disabled:opacity-60 ${
                    ollamaStatus
                      ? 'bg-red-600 hover:bg-red-500 text-white shadow-red-500/25'
                      : 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-500/25'
                  }`}
                >
                  {(ollamaStarting || ollamaStopping) ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Power className="w-4 h-4" />
                  )}
                  <span>
                    {ollamaStarting ? 'Starting...' : ollamaStopping ? 'Stopping...' : ollamaStatus ? 'Stop Ollama' : 'Start Ollama'}
                  </span>
                </button>
              </div>

              {/* Ollama Base URL */}
              <div>
                <label className="block text-slate-400 text-[11px] mb-1">Ollama Base URL</label>
                <input
                  type="text"
                  value={ollamaUrl}
                  onChange={(e) => setOllamaUrl(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-white text-xs"
                  placeholder="http://127.0.0.1:11434"
                />
              </div>
            </div>

            {/* Installed Models */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <HardDrive className="w-3.5 h-3.5 text-cyan-400" />
                  <span className="text-xs font-bold text-white">Installed Models</span>
                  <span className="text-[10px] text-slate-500 bg-slate-800 px-1.5 py-0.5 rounded">{ollamaModels.length}</span>
                </div>
              </div>

              {!ollamaStatus ? (
                <p className="text-[11px] text-slate-500 italic">Start Ollama to view installed models.</p>
              ) : ollamaModels.length === 0 ? (
                <p className="text-[11px] text-slate-500 italic">No models installed. Pull a model below to get started.</p>
              ) : (
                <div className="space-y-1.5 max-h-32 overflow-y-auto">
                  {ollamaModels.map((model) => (
                    <div
                      key={model}
                      className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-950/60 border border-slate-800/50 group hover:border-slate-700 transition"
                    >
                      <div className="flex items-center gap-2">
                        <CheckCircle2 className="w-3 h-3 text-emerald-500" />
                        <span className="text-xs text-slate-200 font-medium">{model}</span>
                      </div>
                      <button
                        onClick={() => handleDeleteModel(model)}
                        className={`p-1 rounded transition text-xs ${
                          confirmDelete === model
                            ? 'bg-red-600 text-white px-2'
                            : 'text-slate-600 hover:text-red-400 opacity-0 group-hover:opacity-100'
                        }`}
                        title={confirmDelete === model ? 'Click again to confirm delete' : 'Delete model'}
                      >
                        {confirmDelete === model ? (
                          <span className="text-[10px] font-bold">Confirm?</span>
                        ) : (
                          <Trash2 className="w-3 h-3" />
                        )}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Pull Models */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
              <div className="flex items-center gap-2">
                <Download className="w-3.5 h-3.5 text-violet-400" />
                <span className="text-xs font-bold text-white">Pull New Model</span>
              </div>

              {/* Pull Progress Bar */}
              {ollamaPullProgress && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-300 font-medium">
                      {ollamaPullProgress.status === 'error' ? (
                        <span className="text-red-400">âœ— Failed: {ollamaPullProgress.error}</span>
                      ) : ollamaPullProgress.status === 'success' ? (
                        <span className="text-emerald-400">âœ“ {ollamaPullProgress.model} pulled successfully!</span>
                      ) : (
                        <>Pulling {ollamaPullProgress.model}: {ollamaPullProgress.status}</>
                      )}
                    </span>
                    {isPulling && (
                      <span className="text-indigo-400 font-bold">{ollamaPullProgress.progress}%</span>
                    )}
                  </div>
                  {isPulling && (
                    <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-indigo-600 to-violet-500 rounded-full transition-all duration-300 ease-out"
                        style={{ width: `${ollamaPullProgress.progress}%` }}
                      />
                    </div>
                  )}
                </div>
              )}

              {/* Recommended Models Quick Pull */}
              <div className="space-y-1.5">
                <p className="text-[10px] text-slate-500 uppercase tracking-wider font-semibold">Recommended Models</p>
                {RECOMMENDED_MODELS.map((m) => {
                  const isInstalled = ollamaModels.includes(m.name);
                  const isCurrentlyPulling = isPulling && ollamaPullProgress?.model === m.name;
                  return (
                    <div
                      key={m.name}
                      className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-950/40 border border-slate-800/40 hover:border-slate-700/60 transition"
                    >
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-white font-semibold">{m.label}</span>
                          <span className="text-[9px] text-slate-500">{m.size}</span>
                          {isInstalled && (
                            <span className="text-[9px] text-emerald-500 bg-emerald-500/10 px-1.5 py-0.5 rounded font-bold">INSTALLED</span>
                          )}
                        </div>
                        <p className="text-[10px] text-slate-500 mt-0.5">{m.desc}</p>
                      </div>
                      <button
                        onClick={() => onOllamaPull(m.name)}
                        disabled={!ollamaStatus || isInstalled || !!isPulling}
                        className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/40 text-indigo-300 text-[10px] font-bold transition disabled:opacity-30 disabled:cursor-not-allowed"
                      >
                        {isCurrentlyPulling ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : isInstalled ? (
                          <Check className="w-3 h-3" />
                        ) : (
                          <Download className="w-3 h-3" />
                        )}
                        <span>{isInstalled ? 'Ready' : 'Pull'}</span>
                      </button>
                    </div>
                  );
                })}
              </div>

              {/* Custom Model Pull */}
              <div className="flex items-center gap-2 mt-2">
                <input
                  type="text"
                  value={customPullModel}
                  onChange={(e) => setCustomPullModel(e.target.value)}
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-white text-xs"
                  placeholder="Or type any model name (e.g. mistral, phi3)..."
                  onKeyDown={(e) => e.key === 'Enter' && handlePullCustom()}
                  disabled={!ollamaStatus || !!isPulling}
                />
                <button
                  onClick={handlePullCustom}
                  disabled={!ollamaStatus || !customPullModel.trim() || !!isPulling}
                  className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold transition active:scale-95 disabled:opacity-40"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Pull</span>
                </button>
              </div>
            </div>

            {/* Active Model Selection */}
            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
              <div className="flex items-center gap-2">
                <Zap className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-xs font-bold text-white">Active Extraction Model</span>
              </div>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-white text-xs"
              >
                <option value="qwen2.5-vl:latest">qwen2.5-vl:latest (Multimodal Vision - Recommended)</option>
                <option value="llama3.2-vision:latest">llama3.2-vision:latest</option>
                <option value="llama3.3:latest">llama3.3:latest (Text & Tables)</option>
                <option value="deepseek-r1:latest">deepseek-r1:latest (Reasoning)</option>
                {ollamaModels
                  .filter((m) => !['qwen2.5-vl:latest', 'llama3.2-vision:latest', 'llama3.3:latest', 'deepseek-r1:latest'].includes(m))
                  .map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))
                }
              </select>
            </div>
          </div>

          {/* Section: Gmail Integration */}
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-300 uppercase tracking-wider">
              <Mail className="w-4 h-4 text-cyan-400" />
              <span>Gmail Ingestion Gateway</span>
            </div>

            <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 text-[11px] mb-1">Gmail Email Address</label>
                <input
                  type="email"
                  value={gmailUser}
                  onChange={(e) => setGmailUser(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-white"
                  placeholder="invoices@yourcompany.com"
                />
              </div>

              <div>
                <label className="block text-slate-400 text-[11px] mb-1">Gmail App Password (16-character token)</label>
                <input
                  type="password"
                  value={gmailAppPassword}
                  onChange={(e) => setGmailAppPassword(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-white"
                  placeholder="â€¢â€¢â€¢â€¢ â€¢â€¢â€¢â€¢ â€¢â€¢â€¢â€¢ â€¢â€¢â€¢â€¢"
                />
                <p className="text-[10px] text-slate-500 mt-1">
                  Generate in Google Account &gt; Security &gt; 2-Step Verification &gt; App passwords.
                </p>
              </div>
            </div>
          </div>

          {/* Section: Test Tools & Simulation */}
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-300 uppercase tracking-wider">
              <PlaySquare className="w-4 h-4 text-emerald-400" />
              <span>Development & Simulation ERP</span>
            </div>

            <div className="p-4 rounded-xl bg-emerald-950/20 border border-emerald-900/40 flex items-center justify-between">
              <div>
                <h4 className="text-xs font-bold text-white">Juno Mock .NET WinForms ERP</h4>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Launch the built-in Windows .NET desktop test application to test automation locally.
                </p>
              </div>

              <a
                href="#"
                onClick={(e) => { e.preventDefault(); handleLaunchMockERP(); }}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-md transition"
              >
                Launch Mock ERP
              </a>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 bg-slate-900/60 border-t border-slate-800 flex items-center justify-end gap-3 px-6">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl text-slate-400 hover:text-white text-xs font-medium transition"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold shadow-lg shadow-blue-500/25 transition active:scale-95"
          >
            {isSaved ? <Check className="w-4 h-4 text-emerald-300" /> : <Save className="w-4 h-4" />}
            <span>{isSaved ? 'Settings Saved' : 'Save Preferences'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

