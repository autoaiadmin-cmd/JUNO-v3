import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Navbar } from './components/Navbar';
import { TrainingStudio } from './components/TrainingStudio';
import { LiveExecutionModal } from './components/LiveExecutionModal';
import { SettingsModal } from './components/SettingsModal';
import { ERPRecipe } from './types';

export default function App() {
  const [recipes, setRecipes] = useState<ERPRecipe[]>([]);
  const [ollamaStatus, setOllamaStatus] = useState<boolean>(false);
  const [ollamaModel, setOllamaModel] = useState<string>('qwen2.5-vl:latest');
  const [ollamaModelsList, setOllamaModelsList] = useState<string[]>([]);
  
  // Shadow Learner state
  const [shadowStatus, setShadowStatus] = useState<{ is_active: boolean; total_observed_sessions: number }>({
    is_active: false,
    total_observed_sessions: 0
  });

  // Execution state & modal
  const [isExecModalOpen, setIsExecModalOpen] = useState<boolean>(false);
  const [execLogs, setExecLogs] = useState<string[]>([]);
  const [execCurrentStep, setExecCurrentStep] = useState<number>(0);
  const [execTotalSteps, setExecTotalSteps] = useState<number>(0);
  const [execStatus, setExecStatus] = useState<string>('running');
  const [execError, setExecError] = useState<string | undefined>(undefined);
  const [execScreenshot, setExecScreenshot] = useState<string | undefined>(undefined);

  // Settings
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);

  // Ollama management state
  const [ollamaStarting, setOllamaStarting] = useState<boolean>(false);
  const [ollamaStopping, setOllamaStopping] = useState<boolean>(false);
  const [ollamaPullProgress, setOllamaPullProgress] = useState<{
    model: string;
    status: string;
    progress: number;
    error?: string;
  } | null>(null);

  const wsRef = useRef<WebSocket | null>(null);

  // Initial Data Fetch
  const fetchData = useCallback(async () => {
    try {
      const [recipesRes, healthRes, shadowRes] = await Promise.all([
        fetch('/api/recipes'),
        fetch('/api/health'),
        fetch('/api/shadow/status')
      ]);

      if (recipesRes.ok) {
        const recipesData = await recipesRes.json();
        setRecipes(recipesData);
      }

      if (healthRes.ok) {
        const healthData = await healthRes.json();
        setOllamaStatus(healthData.ollama?.available || false);
        setOllamaModelsList(healthData.ollama?.models || []);
      }

      if (shadowRes.ok) {
        const shadowData = await shadowRes.json();
        setShadowStatus(shadowData);
      }
    } catch (err) {
      console.error('Error fetching initial app data:', err);
    }
  }, []);

  useEffect(() => {
    fetchData();

    // Setup WebSocket
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/live`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        if (data.type === 'log') {
          setExecLogs((prev) => [...prev, data.message]);
          if (data.completed_steps !== undefined) setExecCurrentStep(data.completed_steps);
          if (data.total_steps !== undefined) setExecTotalSteps(data.total_steps);
          if (data.status) setExecStatus(data.status);
        } else if (data.type === 'step_completed') {
          if (data.completed_steps !== undefined) setExecCurrentStep(data.completed_steps);
        } else if (data.type === 'finished') {
          setExecStatus(data.status || 'completed');
          if (data.error) setExecError(data.error);
          fetchData();
        } else if (data.type === 'ollama_status') {
          setOllamaStatus(data.available ?? false);
          if (data.models) setOllamaModelsList(data.models);
        } else if (data.type === 'shadow_action_observed' || data.type === 'shadow_session_completed') {
          window.dispatchEvent(new CustomEvent('juno_recorder_event', { detail: data }));
          if (data.type === 'shadow_session_completed') {
            setShadowStatus((prev) => ({
              ...prev,
              total_observed_sessions: data.total_sessions || prev.total_observed_sessions + 1
            }));
          }
        } else if (data.type === 'document_attached') {
          window.dispatchEvent(new CustomEvent('juno_recorder_event', { detail: data }));
        }
      } catch (e) {
        // Raw message
      }
    };

    ws.onopen = () => {
      console.log('Connected to Juno live stream WebSocket');
    };

    return () => {
      ws.close();
    };
  }, [fetchData]);

  const handleToggleShadow = async () => {
    try {
      const endpoint = shadowStatus.is_active ? '/api/shadow/stop' : '/api/shadow/start';
      const res = await fetch(endpoint, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setShadowStatus((prev) => ({ ...prev, is_active: data.is_active }));
      }
    } catch (e) {
      console.error('Failed to toggle shadow daemon:', e);
    }
  };

  const handleSaveRecipe = async (recipe: ERPRecipe) => {
    const res = await fetch('/api/recipes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(recipe)
    });
    if (res.ok) {
      await fetchData();
    }
  };

  const handleExecute = async (recipeId: string, customData?: any) => {
    setExecLogs([]);
    setExecCurrentStep(0);
    setExecTotalSteps(0);
    setExecStatus('running');
    setExecError(undefined);
    setExecScreenshot(undefined);
    setIsExecModalOpen(true);

    try {
      const res = await fetch('/api/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recipe_id: recipeId,
          custom_data: customData
        })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.logs && data.logs.length > 0) {
          setExecLogs(data.logs);
        }
        if (data.completed_steps !== undefined) setExecCurrentStep(data.completed_steps);
        if (data.total_steps !== undefined) setExecTotalSteps(data.total_steps);
        if (data.status) setExecStatus(data.status);
        if (data.error) setExecError(data.error);
      }
    } catch (err: any) {
      setExecStatus('failed');
      setExecError(err.message || 'Execution failed');
    }
  };

  // --- Ollama Management Handlers ---
  const handleOllamaStart = async () => {
    setOllamaStarting(true);
    try {
      const res = await fetch('/api/ollama/start', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.status === 'started' || data.status === 'already_running') {
          setOllamaStatus(true);
          if (data.models) setOllamaModelsList(data.models);
        }
      }
    } catch (err) {
      console.error('Failed to start Ollama:', err);
    } finally {
      setOllamaStarting(false);
    }
  };

  const handleOllamaStop = async () => {
    setOllamaStopping(true);
    try {
      await fetch('/api/ollama/stop', { method: 'POST' });
      setOllamaStatus(false);
      setOllamaModelsList([]);
    } catch (err) {
      console.error('Failed to stop Ollama:', err);
    } finally {
      setOllamaStopping(false);
    }
  };

  const handleOllamaPull = async (modelName: string) => {
    try {
      const res = await fetch('/api/ollama/pull', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_name: modelName })
      });
      if (!res.ok) {
        const err = await res.json();
        setOllamaPullProgress({ model: modelName, status: 'error', progress: 0, error: err.detail });
        setTimeout(() => setOllamaPullProgress(null), 4000);
      }
    } catch (err: any) {
      console.error('Failed to pull model:', err);
    }
  };

  const handleOllamaDeleteModel = async (modelName: string) => {
    try {
      const res = await fetch(`/api/ollama/models/${encodeURIComponent(modelName)}`, { method: 'DELETE' });
      if (res.ok) {
        const data = await res.json();
        if (data.remaining_models) setOllamaModelsList(data.remaining_models);
      }
    } catch (err) {
      console.error('Failed to delete model:', err);
    }
  };

  return (
    <div className="h-screen w-screen flex flex-col bg-[#090d16] text-slate-100 overflow-hidden font-['Inter',sans-serif]">
      {/* Top Navbar */}
      <Navbar
        ollamaStatus={ollamaStatus}
        ollamaModel={ollamaModel}
        shadowStatus={shadowStatus}
        onToggleShadow={handleToggleShadow}
        onOpenSettings={() => setIsSettingsOpen(true)}
        onOllamaToggle={ollamaStatus ? handleOllamaStop : handleOllamaStart}
        ollamaToggleLoading={ollamaStarting || ollamaStopping}
      />

      {/* Main Content Area: Focused Shadow Learning Studio */}
      <main className="flex-1 overflow-hidden relative">
        <TrainingStudio
          recipes={recipes}
          onSaveRecipe={handleSaveRecipe}
          onExecuteRecipe={(recipeId, customData) => handleExecute(recipeId, customData)}
        />
      </main>

      {/* Live Automation Execution Modal */}
      <LiveExecutionModal
        isOpen={isExecModalOpen}
        onClose={() => setIsExecModalOpen(false)}
        logs={execLogs}
        currentStep={execCurrentStep}
        totalSteps={execTotalSteps}
        status={execStatus}
        error={execError}
        screenshotPath={execScreenshot}
      />

      {/* Settings Modal */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        ollamaModels={ollamaModelsList}
        ollamaStatus={ollamaStatus}
        ollamaStarting={ollamaStarting}
        ollamaStopping={ollamaStopping}
        onOllamaStart={handleOllamaStart}
        onOllamaStop={handleOllamaStop}
        onOllamaPull={handleOllamaPull}
        onOllamaDeleteModel={handleOllamaDeleteModel}
        ollamaPullProgress={ollamaPullProgress}
      />
    </div>
  );
}
