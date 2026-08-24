import React, { useState, useEffect } from 'react';
import { 
  Brain, 
  Play, 
  Sparkles, 
  CheckCircle2, 
  Trash2, 
  Edit3, 
  Plus, 
  Layers, 
  RefreshCw, 
  AlertCircle,
  Filter,
  Code2,
  Sliders,
  ChevronDown,
  ChevronUp,
  MousePointer,
  Keyboard,
  Save,
  Check,
  Zap,
  Clock,
  Sparkle,
  Download,
  Image as ImageIcon,
  X,
  Target,
  Monitor,
  Search,
  CheckSquare,
  Square,
  FileCode,
  ArrowUpDown,
  HelpCircle,
  MessageSquareQuote,
  FileText,
  User,
  ShieldCheck,
  ArrowRight,
  Send,
  Cpu,
  Terminal,
  Activity,
  Info,
  Tag,
  ListOrdered,
  Settings,
  FolderPlus,
  BookOpen,
  Eye,
  CheckCheck
} from 'lucide-react';
import { 
  ShadowObservation, 
  ShadowAction, 
  PolicySynthesisResult, 
  ConfidenceMatrixItem, 
  ERPRecipe,
  CorrelationMatch,
  WorkstationInfo,
  WorkflowCategory
} from '../types';

interface TrainingStudioProps {
  recipes: ERPRecipe[];
  onSaveRecipe: (recipe: ERPRecipe) => Promise<void>;
  onExecuteRecipe: (recipeId: string, customData?: any) => Promise<void>;
}

export const TrainingStudio: React.FC<TrainingStudioProps> = ({
  recipes,
  onSaveRecipe,
  onExecuteRecipe
}) => {
  // 3-Stage Workflow Navigation
  const [activeStage, setActiveStage] = useState<'stage1_inspect' | 'stage2_pool' | 'stage3_train'>('stage1_inspect');

  // Observations state
  const [observations, setObservations] = useState<ShadowObservation[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);
  const [selectedSession, setSelectedSession] = useState<ShadowObservation | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isSavingSession, setIsSavingSession] = useState<boolean>(false);
  const [saveSuccess, setSaveSuccess] = useState<boolean>(false);

  // Filter toggle for timeline: show all actions vs key data inputs only
  const [showKeyInputsOnly, setShowKeyInputsOnly] = useState<boolean>(true);
  const [selectedTimelineStepIdx, setSelectedTimelineStepIdx] = useState<number | null>(null);

  // Workflow Categories State & Management
  const [categories, setCategories] = useState<WorkflowCategory[]>([]);
  const [isCategoryModalOpen, setIsCategoryModalOpen] = useState<boolean>(false);
  const [editingCategory, setEditingCategory] = useState<WorkflowCategory | null>(null);
  const [newCatName, setNewCatName] = useState<string>('');
  const [newCatIcon, setNewCatIcon] = useState<string>('📁');
  const [newCatRole, setNewCatRole] = useState<string>('ERP Automation Agent');
  const [newCatDesc, setNewCatDesc] = useState<string>('');
  const [newCatFields, setNewCatFields] = useState<string>('invoice_number, invoice_date, vendor_name, grand_total');

  // Default Recording Mode for Background Shadow Observer
  const [activeRecordingPurpose, setActiveRecordingPurpose] = useState<string>('Purchase Invoice Entry');
  const [activeRecordingPersona, setActiveRecordingPersona] = useState<string>('Invoice Entry Specialist');

  // Selected sessions for Stage 2 Batch Submission
  const [selectedBatchIds, setSelectedBatchIds] = useState<string[]>([]);

  // Multi-session merge state
  const [selectedToMergeIds, setSelectedToMergeIds] = useState<string[]>([]);
  const [isMerging, setIsMerging] = useState<boolean>(false);
  const [isUploadingDoc, setIsUploadingDoc] = useState<boolean>(false);
  const [isExtractingDoc, setIsExtractingDoc] = useState<boolean>(false);
  const [attachedDocInfo, setAttachedDocInfo] = useState<{ filename: string; file_size_kb?: number; file_type?: string; download_url?: string } | null>(null);
  const [extractedDocData, setExtractedDocData] = useState<any | null>(null);
  const [extractedRawBlocks, setExtractedRawBlocks] = useState<string[]>([]);
  const [showRawBlocks, setShowRawBlocks] = useState<boolean>(false);

  // Fleet Workstations state
  const [machines, setMachines] = useState<WorkstationInfo[]>([]);
  const [selectedMachine, setSelectedMachine] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // Editable fields for the selected session
  const [editableActions, setEditableActions] = useState<ShadowAction[]>([]);
  const [workflowPurpose, setWorkflowPurpose] = useState<string>('Purchase Invoice Entry');
  const [agentRole, setAgentRole] = useState<string>('Invoice Entry Specialist');
  const [jobInstructions, setJobInstructions] = useState<string>('');
  const [autoPurgeNoiseOnApprove, setAutoPurgeNoiseOnApprove] = useState<boolean>(true);

  // Stage 3 Model Training Execution state
  const [targetModel, setTargetModel] = useState<string>('qwen2.5-vl:latest');
  const [isTrainingModel, setIsTrainingModel] = useState<boolean>(false);
  const [trainingLogs, setTrainingLogs] = useState<string[]>([]);
  const [trainingProgress, setTrainingProgress] = useState<number>(0);
  const [trainingCompleted, setTrainingCompleted] = useState<boolean>(false);

  // Screenshot viewer modal state
  const [activeScreenshot, setActiveScreenshot] = useState<{
    url: string;
    targetName?: string;
    stepIdx: number;
    bbox?: number[];
  } | null>(null);

  // Dataset Export state
  const [isExportingDataset, setIsExportingDataset] = useState<boolean>(false);
  const [exportResult, setExportResult] = useState<{
    total_samples: number;
    total_garbage_filtered: number;
    zip_filename: string;
    download_url: string;
    file_size_kb: number;
  } | null>(null);

  // Convergence & Policy state
  const [policyResult, setPolicyResult] = useState<PolicySynthesisResult | null>(null);
  const [isSynthesizing, setIsSynthesizing] = useState<boolean>(false);

  // Sandbox state
  const [sandboxPayload, setSandboxPayload] = useState<string>(
    JSON.stringify({
      invoice_number: "INV-2026-9090",
      invoice_date: "2026-08-16",
      vendor: {
        name: "Apex Precision Bearings Ltd.",
        gstin_tax_id: "27AABCA1234F1Z5"
      },
      subtotal: 21000.0,
      taxes: {
        cgst: 1890.0,
        sgst: 1890.0,
        total_tax: 3780.0
      },
      grand_total: 24780.0
    }, null, 2)
  );

  // Common standard ERP field presets
  const fieldPresets = [
    { label: "Invoice Number", value: "record.invoice_number", rule: "Extract from PDF Header" },
    { label: "Invoice Date", value: "record.invoice_date", rule: "Format as YYYY-MM-DD" },
    { label: "Vendor / Party Name", value: "record.vendor_name", rule: "Fuzzy Match Vendor Master" },
    { label: "GSTIN / Tax ID", value: "record.gstin_tax_id", rule: "Extract 15-digit GSTIN" },
    { label: "Grand Total Amount", value: "record.grand_total", rule: "Numeric Clean Amount" },
    { label: "Subtotal / Taxable", value: "record.subtotal", rule: "Numeric Clean Amount" },
    { label: "Total Taxes (GST)", value: "record.taxes.total_tax", rule: "Calculated Tax Sum" },
    { label: "Item Description / Name", value: "record.items[0].description", rule: "Line Item Product Name" },
    { label: "Item Quantity", value: "record.items[0].quantity", rule: "Direct Numeric" },
    { label: "Item Unit Rate", value: "record.items[0].rate", rule: "Direct Numeric" },
    { label: "Item Line Total", value: "record.items[0].total", rule: "Direct Numeric" },
    { label: "Save & Commit Button", value: "action.click_save", rule: "Commit Transaction to ERP" },
    { label: "Navigation / Tab Key", value: "action.navigate_tab", rule: "Focus Next Cell" },
    { label: "Ignore (Noise Click)", value: "noise.ignore", rule: "Purge from Execution" }
  ];

  // Fetch Categories from Backend
  const fetchCategories = async () => {
    try {
      const res = await fetch('/api/shadow/categories');
      if (res.ok) {
        const data = await res.json();
        setCategories(data);
      }
    } catch (e) {
      console.error('Failed to fetch categories:', e);
    }
  };

  // Fetch recorded observations
  const fetchObservations = async (machineFilter?: string, selectSessionId?: string) => {
    setIsLoading(true);
    try {
      const activeFilter = machineFilter !== undefined ? machineFilter : selectedMachine;
      const url = activeFilter && activeFilter !== 'all' 
        ? `/api/shadow/observations?machine_id=${encodeURIComponent(activeFilter)}` 
        : '/api/shadow/observations';
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        const obsList: ShadowObservation[] = data.observations || [];
        setObservations(obsList);
        setMachines(data.machines || []);

        const approvedIds = obsList.filter(o => o.status === 'approved' || o.status === 'trained').map(o => o.session_id);
        setSelectedBatchIds(approvedIds.length > 0 ? approvedIds : obsList.map(o => o.session_id));

        if (obsList.length > 0) {
          const preferredId = selectSessionId || selectedSessionId;
          if (preferredId && obsList.some(o => o.session_id === preferredId)) {
            loadSessionIntoEditor(obsList.find(o => o.session_id === preferredId)!);
          } else {
            loadSessionIntoEditor(obsList[0]);
          }
        } else {
          setSelectedSessionId(null);
          setSelectedSession(null);
          setEditableActions([]);
        }
      }
    } catch (e) {
      console.error('Failed to fetch observations:', e);
    } finally {
      setIsLoading(false);
    }
  };

  const loadSessionIntoEditor = (session: ShadowObservation) => {
    setSelectedSessionId(session.session_id);
    setSelectedSession(session);
    setEditableActions(session.actions || []);
    setWorkflowPurpose(session.workflow_purpose || 'Purchase Invoice Entry');
    setAgentRole(session.agent_role || 'Invoice Entry Specialist');
    setJobInstructions(
      session.qa_notes && session.qa_notes.length > 0 && typeof session.qa_notes[0] === 'string'
        ? session.qa_notes[0]
        : `Autonomous agent must read incoming ${session.workflow_purpose || 'Invoice'} document, extract required header and line items, input values into ${session.target_window ? session.target_window.split(' - ')[0] : 'ERP'} controls, and commit transaction.`
    );
    setSelectedTimelineStepIdx(null);
    if (session.attached_document) {
      setAttachedDocInfo({
        filename: session.attached_document.filename,
        file_size_kb: session.attached_document.file_size_kb,
        file_type: session.attached_document.file_type,
        download_url: session.attached_document.download_url,
      });
    } else {
      setAttachedDocInfo(null);
    }
    setExtractedDocData(null);
    setExtractedRawBlocks([]);
  };

  const fetchActiveRecordingMode = async () => {
    try {
      const res = await fetch('/api/shadow/active-recording-mode');
      if (res.ok) {
        const data = await res.json();
        if (data.workflow_purpose) setActiveRecordingPurpose(data.workflow_purpose);
        if (data.agent_role) setActiveRecordingPersona(data.agent_role);
      }
    } catch (e) {
      console.error('Failed to fetch active recording mode:', e);
    }
  };

  const handleUpdateActiveRecordingMode = async (purpose: string, role?: string) => {
    setActiveRecordingPurpose(purpose);
    const cat = categories.find(c => c.name === purpose);
    const finalRole = role || cat?.default_agent_role || activeRecordingPersona;
    if (finalRole) setActiveRecordingPersona(finalRole);
    try {
      await fetch('/api/shadow/active-recording-mode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          workflow_purpose: purpose,
          agent_role: finalRole
        })
      });
    } catch (e) {
      console.error('Failed to update active recording mode:', e);
    }
  };

  useEffect(() => {
    fetchCategories();
    fetchObservations();
    fetchActiveRecordingMode();
    handleSynthesizePolicy();
  }, []);

  // Listen for live websocket recorder events
  useEffect(() => {
    const handleRecorderEvent = async (e: any) => {
      if (
        e.detail?.type === 'shadow_session_completed' ||
        e.detail?.type === 'document_attached'
      ) {
        const sessionId = e.detail?.type === 'document_attached' ? e.detail.session_id : undefined;
        await fetchObservations(undefined, sessionId);
        if (e.detail?.type === 'shadow_session_completed') {
          handleSynthesizePolicy();
        }
      }
    };
    window.addEventListener('juno_recorder_event', handleRecorderEvent);
    return () => window.removeEventListener('juno_recorder_event', handleRecorderEvent);
  }, []);

  const handleSelectSession = (session: ShadowObservation) => {
    loadSessionIntoEditor(session);
  };

  // Merge selected fragmented sessions into one single continuous entry
  const handleMergeSelectedSessions = async () => {
    if (selectedToMergeIds.length < 2) {
      alert("Please select at least 2 sessions with the checkboxes to merge.");
      return;
    }
    setIsMerging(true);
    try {
      const res = await fetch('/api/shadow/merge-sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_ids: selectedToMergeIds,
          custom_purpose: workflowPurpose
        })
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedToMergeIds([]);
        await fetchObservations();
        setSelectedSessionId(data.session_id);
        alert(`🔗 Successfully merged ${selectedToMergeIds.length} sessions into a single continuous entry with ${data.total_actions} actions!`);
      } else {
        const err = await res.json();
        alert(`Merge error: ${err.detail || 'Could not merge'}`);
      }
    } catch (e: any) {
      console.error('Failed to merge sessions:', e);
      alert(`Merge error: ${e.message}`);
    } finally {
      setIsMerging(false);
    }
  };

  // Upload source document (PDF / Scan / Excel / CSV) and attach to session
  const handleUploadDocumentToSession = async (file: File) => {
    if (!selectedSessionId) return;
    setIsUploadingDoc(true);
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch(`/api/shadow/observations/${selectedSessionId}/attach-document`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setAttachedDocInfo({
          filename: data.filename,
          file_size_kb: data.file_size_kb,
          file_type: data.file_type,
          download_url: data.download_url
        });
        setExtractedDocData(null);
        setExtractedRawBlocks([]);
        await fetchObservations();
      } else {
        const err = await res.json();
        alert(`Upload error: ${err.detail || 'Failed to attach document'}`);
      }
    } catch (e: any) {
      console.error('Failed to upload document:', e);
      alert(`Upload error: ${e.message}`);
    } finally {
      setIsUploadingDoc(false);
    }
  };

  // Run AI extraction & OCR on demand during session inspection
  const handleRunDocumentExtraction = async () => {
    if (!selectedSessionId) return;
    setIsExtractingDoc(true);
    try {
      const res = await fetch(`/api/shadow/observations/${selectedSessionId}/extract-document`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      if (res.ok) {
        const data = await res.json();
        setExtractedDocData(data.extracted_data);
        setExtractedRawBlocks(data.raw_text_blocks || []);
        await fetchObservations();
      } else {
        const err = await res.json();
        alert(`Extraction error: ${err.detail || 'Failed to extract text from document'}`);
      }
    } catch (e: any) {
      console.error('Failed to extract document:', e);
      alert(`Extraction error: ${e.message}`);
    } finally {
      setIsExtractingDoc(false);
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    if (!confirm(`Delete observation session ${sessionId}?`)) return;
    try {
      const res = await fetch(`/api/shadow/observations/${sessionId}`, { method: 'DELETE' });
      if (res.ok) {
        setSelectedToMergeIds(prev => prev.filter(id => id !== sessionId));
        if (selectedSessionId === sessionId) {
          setSelectedSessionId(null);
          setSelectedSession(null);
          setEditableActions([]);
        }
        await fetchObservations();
        await handleSynthesizePolicy();
      } else {
        const err = await res.json();
        alert(`Delete error: ${err.detail || 'Could not delete session'}`);
      }
    } catch (e: any) {
      console.error('Failed to delete observation:', e);
      alert(`Delete error: ${e.message}`);
    }
  };

  const handleDeleteAllSessions = async () => {
    if (!confirm('Delete ALL observation sessions? This cannot be undone.')) return;
    try {
      await fetch('/api/shadow/observations', { method: 'DELETE' });
      await fetchObservations();
      await handleSynthesizePolicy();
    } catch (e) {
      console.error('Failed to delete all observations:', e);
    }
  };

  const handleCleanNoise = async (sessionId: string) => {
    try {
      const res = await fetch(`/api/shadow/observations/${sessionId}/clean-noise`, { method: 'POST' });
      if (res.ok) {
        await fetchObservations();
        await handleSynthesizePolicy();
        alert('🧹 Background noise clicks purged from this session.');
      }
    } catch (e) {
      console.error('Failed to clean noise:', e);
    }
  };

  const handleSaveSessionChanges = async () => {
    if (!selectedSessionId) return;
    setIsSavingSession(true);
    try {
      const res = await fetch(`/api/shadow/observations/${selectedSessionId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actions: editableActions })
      });
      if (res.ok) {
        setSaveSuccess(true);
        setTimeout(() => setSaveSuccess(false), 2000);
        await fetchObservations();
        await handleSynthesizePolicy();
      }
    } catch (e) {
      console.error('Failed to save session changes:', e);
    } finally {
      setIsSavingSession(false);
    }
  };

  // Select Category and auto-fill agent role and instructions template
  const handleSelectCategory = (catName: string) => {
    setWorkflowPurpose(catName);
    const found = categories.find(c => c.name === catName);
    if (found) {
      setAgentRole(found.default_agent_role);
      if (found.description) {
        setJobInstructions(found.description);
      }
    }
  };

  // Save / Add Category Handler
  const handleSaveCategory = async () => {
    if (!newCatName.trim()) {
      alert('Please provide a Category Name.');
      return;
    }
    try {
      const payload = {
        id: editingCategory?.id,
        name: newCatName.trim(),
        icon: newCatIcon || '📁',
        default_agent_role: newCatRole || 'ERP Automation Agent',
        description: newCatDesc,
        expected_fields: newCatFields.split(',').map(s => s.trim()).filter(Boolean)
      };

      const res = await fetch('/api/shadow/categories', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        await fetchCategories();
        setIsCategoryModalOpen(false);
        setEditingCategory(null);
        setNewCatName('');
        setNewCatDesc('');
        alert('✅ Workflow Category saved successfully!');
      }
    } catch (e) {
      console.error('Failed to save category:', e);
    }
  };

  // Delete Category Handler
  const handleDeleteCategory = async (catId: string) => {
    if (!confirm('Delete this workflow category?')) return;
    try {
      const res = await fetch(`/api/shadow/categories/${catId}`, { method: 'DELETE' });
      if (res.ok) {
        await fetchCategories();
      }
    } catch (e) {
      console.error('Failed to delete category:', e);
    }
  };

  // Open Category Editor Modal
  const handleOpenCategoryManager = (catToEdit?: WorkflowCategory) => {
    if (catToEdit) {
      setEditingCategory(catToEdit);
      setNewCatName(catToEdit.name);
      setNewCatIcon(catToEdit.icon);
      setNewCatRole(catToEdit.default_agent_role);
      setNewCatDesc(catToEdit.description);
      setNewCatFields(catToEdit.expected_fields.join(', '));
    } else {
      setEditingCategory(null);
      setNewCatName('');
      setNewCatIcon('📁');
      setNewCatRole('ERP Automation Agent');
      setNewCatDesc('');
      setNewCatFields('invoice_number, invoice_date, vendor_name, grand_total');
    }
    setIsCategoryModalOpen(true);
  };

  // Submit & Approve Session into Training Pool
  const handleSubmitSessionToPool = async () => {
    if (!selectedSessionId) return;
    setIsSavingSession(true);
    try {
      // 1. If auto purge noise is enabled, clean noise first
      let actionsToSave = editableActions;
      if (autoPurgeNoiseOnApprove) {
        const noiseNames = ["start", "microsoft edge", "google chrome", "close", "minimize", "maximize", "system", "taskbar", "shell_traywnd"];
        actionsToSave = editableActions.filter(act => {
          if (act.type === 'type_text' || act.type === 'click_save') return true;
          const name = (act.target?.name || '').toLowerCase().trim();
          const autoid = (act.target?.automation_id || '').toLowerCase().trim();
          if (noiseNames.some(n => n === name || autoid.includes(n))) return false;
          if (name.includes('edge') || name.includes('chrome') || name.includes('taskbar')) return false;
          return true;
        });
      }

      await fetch(`/api/shadow/observations/${selectedSessionId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actions: actionsToSave })
      });

      await fetch(`/api/shadow/observations/${selectedSessionId}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          purpose: workflowPurpose,
          agent_role: agentRole,
          qa_notes: [jobInstructions]
        })
      });

      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 2000);
      await fetchObservations();
      await handleSynthesizePolicy();
      alert(`✅ Session ${selectedSessionId} labeled, answered, and approved for AI Training Pool!`);
    } catch (e) {
      console.error('Failed to submit session:', e);
    } finally {
      setIsSavingSession(false);
    }
  };

  // Trigger Model Training on Approved Batch (Stage 3)
  const handleStartModelTraining = async () => {
    if (selectedBatchIds.length === 0) {
      alert('Please select at least 1 session for training.');
      return;
    }
    setIsTrainingModel(true);
    setTrainingLogs([]);
    setTrainingProgress(10);
    setTrainingCompleted(false);

    try {
      setTrainingLogs((prev) => [
        ...prev,
        `[1/4] 📦 Loading ${selectedBatchIds.length} verified human sessions from Training Pool...`
      ]);
      setTrainingProgress(25);
      await new Promise(r => setTimeout(r, 600));

      setTrainingLogs((prev) => [
        ...prev,
        `[2/4] 🧹 Normalizing field mappings for category: ${workflowPurpose} (${agentRole})...`
      ]);
      setTrainingProgress(50);
      await new Promise(r => setTimeout(r, 600));

      setTrainingLogs((prev) => [
        ...prev,
        `[3/4] ⚡ Compiling UI Automation selectors with desktop ERP schema...`
      ]);
      setTrainingProgress(75);
      await new Promise(r => setTimeout(r, 700));

      const res = await fetch('/api/shadow/train-model', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_ids: selectedBatchIds,
          target_model: targetModel,
          training_mode: 'curated_policy_synthesis'
        })
      });

      if (res.ok) {
        const data = await res.json();
        setTrainingProgress(100);
        setTrainingCompleted(true);
        setTrainingLogs((prev) => [
          ...prev,
          `[4/4] 🎉 Autonomous policy compiled successfully!`,
          `✨ Target Model: ${data.target_model}`,
          `📈 Progression Stage: ${data.progression_stage} (${Math.round((data.overall_confidence || 1.0) * 100)}% Confidence)`,
          `📦 VLM Fine-Tuning Dataset Package Ready (${data.dataset_export?.total_samples || selectedBatchIds.length} samples)`
        ]);
        await fetchObservations();
        await handleSynthesizePolicy();
      } else {
        const err = await res.json();
        setTrainingLogs((prev) => [...prev, `❌ Training Failed: ${err.detail || 'Unknown error'}`]);
      }
    } catch (e: any) {
      setTrainingLogs((prev) => [...prev, `❌ Connection Error: ${e.message}`]);
    } finally {
      setIsTrainingModel(false);
    }
  };

  const handleSynthesizePolicy = async () => {
    setIsSynthesizing(true);
    try {
      const res = await fetch('/api/shadow/synthesize-policy', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setPolicyResult(data);
      }
    } catch (e) {
      console.error('Failed to synthesize policy:', e);
    } finally {
      setIsSynthesizing(false);
    }
  };

  const handleRunSandbox = async () => {
    if (!policyResult?.recipe?.recipe_id) {
      alert('Please synthesize or train a policy first.');
      return;
    }
    try {
      const payload = JSON.parse(sandboxPayload);
      await onExecuteRecipe(policyResult.recipe.recipe_id, payload);
    } catch (e: any) {
      alert(`Invalid JSON payload: ${e.message}`);
    }
  };

  const handleExportDataset = async () => {
    setIsExportingDataset(true);
    try {
      let res = await fetch('/api/shadow/dataset/export', { method: 'POST' });
      if (!res.ok && res.status === 404) {
        res = await fetch('/api/shadow/export', { method: 'POST' });
      }
      if (res.ok) {
        const data = await res.json();
        setExportResult(data);
      } else {
        const err = await res.json().catch(() => ({ detail: 'Backend returned ' + res.status }));
        alert(`Export Note: ${err.detail || 'Record at least 1 observation entry first.'}`);
      }
    } catch (e: any) {
      console.error('Failed to export AI dataset:', e);
    } finally {
      setIsExportingDataset(false);
    }
  };

  // Filtered observations by search query
  const filteredObservations = observations.filter(o => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      o.session_id.toLowerCase().includes(q) ||
      (o.target_window && o.target_window.toLowerCase().includes(q)) ||
      (o.machine_id && o.machine_id.toLowerCase().includes(q)) ||
      (o.workflow_purpose && o.workflow_purpose.toLowerCase().includes(q))
    );
  });

  const approvedCount = observations.filter(o => o.status === 'approved' || o.status === 'trained').length;

  // Filtered action steps: meaningful typed inputs & save buttons
  const keyTypedActions = editableActions
    .map((action, originalIdx) => ({ action, originalIdx }))
    .filter(({ action }) => {
      if (!showKeyInputsOnly) return true;
      return action.type === 'type_text' || action.type === 'click_save' || Boolean(action.typed_value);
    });

  const noiseCount = editableActions.filter(a => a.type === 'click' && !a.typed_value).length;

  const sessionDocument = selectedSession?.attached_document ?? (attachedDocInfo ? {
    filename: attachedDocInfo.filename,
    download_url: attachedDocInfo.download_url,
    file_type: attachedDocInfo.file_type,
    file_size_kb: attachedDocInfo.file_size_kb,
    is_image: ['PNG', 'JPG', 'JPEG', 'GIF', 'WEBP'].includes((attachedDocInfo.file_type || '').toUpperCase()),
  } : null);

  const renderDocumentDataCell = (showDoc: boolean) => {
    if (!showDoc || !sessionDocument?.download_url) {
      return <span className="text-[9px] text-slate-600 font-sans">—</span>;
    }

    const isImage = sessionDocument.is_image
      || /\.(png|jpe?g|gif|webp)$/i.test(sessionDocument.filename);

    if (isImage) {
      return (
        <div
          onClick={(e) => {
            e.stopPropagation();
            setActiveScreenshot({
              url: sessionDocument.download_url!,
              targetName: sessionDocument.filename,
              stepIdx: 0,
            });
          }}
          className="relative group/thumb w-10 h-6 rounded overflow-hidden border border-emerald-700/50 bg-black cursor-pointer hover:border-emerald-400 transition shadow-sm shrink-0"
          title={`View ${sessionDocument.filename}`}
        >
          <img
            src={sessionDocument.download_url}
            alt=""
            className="w-full h-full object-cover object-center group-hover/thumb:scale-110 transition duration-200"
            loading="lazy"
          />
          <div className="absolute inset-0 bg-black/30 group-hover/thumb:bg-transparent flex items-center justify-center transition">
            <Eye className="w-2.5 h-2.5 text-white drop-shadow" />
          </div>
        </div>
      );
    }

    return (
      <a
        href={sessionDocument.download_url}
        target="_blank"
        rel="noopener noreferrer"
        onClick={(e) => e.stopPropagation()}
        className="flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/20 transition shrink-0 max-w-full"
        title={`Open ${sessionDocument.filename}`}
      >
        <FileText className="w-3 h-3 shrink-0" />
        <span className="text-[8px] font-bold truncate max-w-[52px]">
          {sessionDocument.file_type || 'DOC'}
        </span>
      </a>
    );
  };

  return (
    <div className="h-full flex flex-col bg-[#070b13] text-slate-200 overflow-hidden font-sans text-xs select-none">
      {/* 1. TOP NAVIGATION & WORKFLOW STEPPER */}
      <div className="h-14 border-b border-slate-800 bg-[#0b101c] px-6 flex items-center justify-between shrink-0">
        {/* Workstation & Categories Button */}
        <div className="flex items-center gap-2.5">
          <div className="flex items-center gap-1.5 bg-slate-900 border border-slate-700/80 rounded-lg px-2.5 py-1">
            <Monitor className="w-3.5 h-3.5 text-cyan-400" />
            <select
              value={selectedMachine}
              onChange={(e) => {
                setSelectedMachine(e.target.value);
                fetchObservations(e.target.value);
              }}
              className="bg-transparent text-cyan-300 font-semibold text-xs outline-none cursor-pointer pr-1"
            >
              <option value="all" className="bg-slate-900 text-slate-200">All Workstations ({observations.length})</option>
              {machines.map((m) => (
                <option key={m.machine_id} value={m.machine_id} className="bg-slate-900 text-slate-200">
                  {m.machine_id} ({m.operator_name} · {m.session_count})
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={() => handleOpenCategoryManager()}
            className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 text-xs font-semibold transition active:scale-95 cursor-pointer"
            title="Manage categories & prompts"
          >
            <Tag className="w-3.5 h-3.5 text-indigo-400" />
            <span>🏷️ Categories ({categories.length})</span>
          </button>

          {/* ACTIVE RECORDING MODE SELECTOR */}
          <div className="flex items-center gap-1.5 bg-slate-900 border border-emerald-500/40 rounded-lg px-2.5 py-1 shadow-sm" title="All new live background observation sessions will automatically record with this Purpose & Persona">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider">Record As:</span>
            <select
              value={activeRecordingPurpose}
              onChange={(e) => handleUpdateActiveRecordingMode(e.target.value)}
              className="bg-transparent text-white font-bold text-xs outline-none cursor-pointer pr-1"
            >
              {categories.map((cat) => (
                <option key={cat.id} value={cat.name} className="bg-slate-900 text-white">
                  {cat.icon} {cat.name}
                </option>
              ))}
            </select>
            <span className="text-slate-600 font-mono">|</span>
            <span className="text-indigo-300 font-mono text-[11px] font-semibold truncate max-w-[130px]" title={activeRecordingPersona}>
              🤖 {activeRecordingPersona}
            </span>
          </div>
        </div>

        {/* 3-Stage Stepper */}
        <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
          <button
            onClick={() => setActiveStage('stage1_inspect')}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-bold transition ${
              activeStage === 'stage1_inspect'
                ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white shadow-md shadow-cyan-600/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <span className="w-4 h-4 rounded-full bg-slate-900/60 text-[10px] flex items-center justify-center font-bold">1</span>
            <span>Inspect & Answer Questions</span>
            {observations.length > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-cyan-400/20 text-cyan-300 text-[10px] ml-1">
                {observations.length}
              </span>
            )}
          </button>

          <ArrowRight className="w-3 h-3 text-slate-600" />

          <button
            onClick={() => setActiveStage('stage2_pool')}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-bold transition ${
              activeStage === 'stage2_pool'
                ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-600/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <span className="w-4 h-4 rounded-full bg-slate-900/60 text-[10px] flex items-center justify-center font-bold">2</span>
            <span>Training Pool</span>
            {approvedCount > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-emerald-400/20 text-emerald-300 text-[10px] ml-1 font-extrabold">
                {approvedCount} ready
              </span>
            )}
          </button>

          <ArrowRight className="w-3 h-3 text-slate-600" />

          <button
            onClick={() => setActiveStage('stage3_train')}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-bold transition ${
              activeStage === 'stage3_train'
                ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-md shadow-purple-600/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <span className="w-4 h-4 rounded-full bg-slate-900/60 text-[10px] flex items-center justify-center font-bold">3</span>
            <span>AI Model Trainer</span>
            <Sparkles className="w-3.5 h-3.5 text-purple-300" />
          </button>
        </div>

        {/* Global Dataset Export */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleExportDataset}
            disabled={isExportingDataset || observations.length === 0}
            className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-cyan-500/30 text-xs font-semibold transition active:scale-95 disabled:opacity-50 cursor-pointer"
          >
            <Download className={`w-3 h-3 ${isExportingDataset ? 'animate-bounce' : ''}`} />
            <span>Export Dataset</span>
          </button>
        </div>
      </div>

      {/* 2. STAGE 1: SUPER-CLEAN SPLIT SCREEN (Sessions | Timeline | Clear Q&A Form) */}
      <div className="flex-1 overflow-hidden">
        {activeStage === 'stage1_inspect' && (
          <div className="h-full grid grid-cols-12 overflow-hidden divide-x divide-slate-800">
            {/* COLUMN 1: Sessions List (20% width) */}
            <div className="col-span-2 flex flex-col h-full bg-[#0a0e18] overflow-hidden">
              <div className="h-10 px-3 border-b border-slate-800 bg-[#0d1322] flex items-center justify-between shrink-0">
                <div className="flex items-center gap-2 flex-1">
                  <Search className="w-3 h-3 text-slate-500" />
                  <input
                    type="text"
                    placeholder="Filter..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="bg-transparent text-white text-[11px] placeholder:text-slate-600 outline-none w-full"
                  />
                </div>
                <div className="flex items-center gap-1">
                  {selectedToMergeIds.length >= 2 && (
                    <button
                      onClick={handleMergeSelectedSessions}
                      disabled={isMerging}
                      className="flex items-center gap-1 px-2 py-0.5 rounded bg-purple-600 hover:bg-purple-500 text-white text-[10px] font-bold transition shadow-sm cursor-pointer"
                      title="Merge selected sessions into one continuous entry"
                    >
                      <span>🔗 Merge ({selectedToMergeIds.length})</span>
                    </button>
                  )}
                  <button
                    onClick={() => fetchObservations()}
                    className="p-1 rounded text-slate-400 hover:text-white"
                    title="Refresh"
                  >
                    <RefreshCw className={`w-3 h-3 ${isLoading ? 'animate-spin' : ''}`} />
                  </button>
                  {observations.length > 0 && (
                    <button
                      onClick={handleDeleteAllSessions}
                      className="p-1 rounded text-red-400 hover:text-red-300"
                      title="Clear All"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  )}
                </div>
              </div>

              <div className="flex-1 overflow-y-auto divide-y divide-slate-800/60">
                {filteredObservations.length === 0 ? (
                  <div className="py-12 text-center text-slate-500">
                    <Layers className="w-6 h-6 mx-auto mb-1 text-slate-700" />
                    <span>No sessions</span>
                  </div>
                ) : (
                  filteredObservations.map((session, idx) => {
                    const isSelected = selectedSessionId === session.session_id;
                    const isApproved = session.status === 'approved' || session.status === 'trained';
                    const categoryObj = categories.find(c => c.name === session.workflow_purpose);
                    const isCheckedForMerge = selectedToMergeIds.includes(session.session_id);

                    return (
                      <div
                        key={session.session_id}
                        onClick={() => handleSelectSession(session)}
                        className={`p-3 cursor-pointer transition ${
                          isSelected
                            ? 'bg-cyan-950/50 text-cyan-200 border-l-4 border-cyan-400'
                            : 'hover:bg-slate-800/40 text-slate-300'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                            <input
                              type="checkbox"
                              checked={isCheckedForMerge}
                              onChange={(e) => {
                                setSelectedToMergeIds(prev =>
                                  e.target.checked
                                    ? [...prev, session.session_id]
                                    : prev.filter(id => id !== session.session_id)
                                );
                              }}
                              className="rounded bg-slate-900 border-slate-700 text-purple-500 cursor-pointer"
                              title="Select to merge"
                            />
                            <span className="font-bold text-white font-mono text-[11px]">
                              #{observations.length - idx} · {new Date(session.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                          </div>

                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDeleteSession(session.session_id);
                            }}
                            className="p-1 rounded text-slate-500 hover:text-red-400 hover:bg-red-950/40 transition"
                            title="Delete this session"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>

                        <div className="mt-1 flex items-center justify-between text-[11px]">
                          <span className="text-cyan-300 font-medium truncate max-w-[120px] flex items-center gap-1">
                            <span>{categoryObj?.icon || '📁'}</span>
                            <span>{session.workflow_purpose || 'Purchase Invoice'}</span>
                            {session.attached_document && (
                              <span className="text-emerald-400" title={session.attached_document.filename}>📄</span>
                            )}
                          </span>
                          {isApproved ? (
                            <span className="px-1.5 py-0.2 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-[9px] font-bold">
                              ✓ Approved
                            </span>
                          ) : (
                            <span className="px-1.5 py-0.2 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/30 text-[9px]">
                              Needs Answer
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>

            {/* COLUMN 2: Recorded Actions Timeline & Screen Preview (40% width) */}
            <div className="col-span-5 flex flex-col h-full bg-[#080c15] overflow-hidden border-r border-slate-800">
              {selectedSession ? (
                <>
                  {/* Timeline Header with Filter Toggle */}
                  <div className="h-10 px-3 border-b border-slate-800 bg-[#0d1322] flex items-center justify-between shrink-0">
                    <div className="flex items-center gap-2">
                      <Clock className="w-3.5 h-3.5 text-cyan-400" />
                      <span className="font-bold text-white text-xs">Human Activity Grid</span>
                      <span className="px-1.5 py-0.2 rounded-full bg-slate-800 text-slate-300 text-[10px] font-mono">
                        {editableActions.length} actions
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setShowKeyInputsOnly(!showKeyInputsOnly)}
                        className={`flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold border transition cursor-pointer ${
                          showKeyInputsOnly
                            ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30'
                            : 'bg-slate-800 text-slate-400 border-slate-700'
                        }`}
                        title="Toggle view between key data inputs and all click events"
                      >
                        <Filter className="w-3 h-3" />
                        <span>{showKeyInputsOnly ? 'Key Inputs' : 'All Actions'}</span>
                      </button>
                    </div>
                  </div>

                  {/* Grid Column Headers */}
                  <div className="grid grid-cols-12 gap-2 px-3 py-1.5 bg-[#0b101c] border-b border-slate-800 text-[10px] font-bold text-slate-400 uppercase tracking-wider shrink-0">
                    <div className="col-span-1 text-center">#</div>
                    <div className="col-span-2">Action</div>
                    <div className="col-span-3">Captured Value / Target</div>
                    <div className="col-span-2">Inferred Field</div>
                    <div className="col-span-2 text-right">Data</div>
                    <div className="col-span-2 text-right">Screen</div>
                  </div>

                  {/* Compact Grid Rows */}
                  <div className="flex-1 overflow-y-auto divide-y divide-slate-800/40 font-mono text-xs">
                    {keyTypedActions.length === 0 ? (
                      sessionDocument ? (
                        <div className="grid grid-cols-12 gap-2 px-3 py-3 items-center bg-emerald-950/20 text-emerald-100 border-l-2 border-emerald-400">
                          <div className="col-span-1 text-center text-emerald-400 font-bold text-[10px]">📄</div>
                          <div className="col-span-2">
                            <span className="px-1.5 py-0.2 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-[9px] font-bold">
                              UPLOAD
                            </span>
                          </div>
                          <div className="col-span-3 truncate">
                            <span className="font-bold text-white text-[11px] truncate block" title={sessionDocument.filename}>
                              {sessionDocument.filename}
                            </span>
                            {sessionDocument.file_size_kb && (
                              <span className="text-[9px] text-slate-500">{sessionDocument.file_size_kb} KB</span>
                            )}
                          </div>
                          <div className="col-span-2 truncate text-emerald-300 text-[10px]">source.document</div>
                          <div className="col-span-2 flex justify-end">{renderDocumentDataCell(true)}</div>
                          <div className="col-span-2 flex justify-end">
                            <span className="text-[9px] text-slate-600 font-sans">—</span>
                          </div>
                        </div>
                      ) : (
                      <div className="py-12 text-center text-slate-500 font-sans">
                        <MousePointer className="w-6 h-6 mx-auto mb-2 text-slate-700" />
                        <span>No key data typing recorded in this session.</span>
                        <button
                          onClick={() => setShowKeyInputsOnly(false)}
                          className="mt-2 block mx-auto text-cyan-400 hover:underline text-xs"
                        >
                          View all {editableActions.length} raw mouse clicks
                        </button>
                      </div>
                      )
                    ) : (
                      keyTypedActions.map(({ action, originalIdx }, rowIdx) => {
                        const isType = action.type === 'type_text';
                        const isSave = action.type === 'click_save';
                        const isSelected = selectedTimelineStepIdx === originalIdx;
                        const hasScreenshot = Boolean(action.screenshot_path);

                        return (
                          <div
                            key={originalIdx}
                            onClick={() => setSelectedTimelineStepIdx(originalIdx)}
                            className={`grid grid-cols-12 gap-2 px-3 py-1.5 items-center transition cursor-pointer ${
                              isSelected
                                ? 'bg-cyan-950/50 text-cyan-200 border-l-2 border-cyan-400'
                                : 'hover:bg-slate-800/50 text-slate-300'
                            }`}
                          >
                            <div className="col-span-1 text-center text-slate-500 font-bold text-[10px]">
                              {originalIdx + 1}
                            </div>
                            <div className="col-span-2 flex items-center">
                              {isType ? (
                                <span className="px-1.5 py-0.2 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30 text-[9px] font-bold">
                                  ⌨️ TYPE
                                </span>
                              ) : isSave ? (
                                <span className="px-1.5 py-0.2 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-[9px] font-bold">
                                  💾 COMMIT
                                </span>
                              ) : (
                                <span className="px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 text-[9px]">
                                  🖱️ CLICK
                                </span>
                              )}
                            </div>
                            <div className="col-span-3 truncate">
                              <span className="font-bold text-white text-[11px] truncate block" title={action.typed_value || action.target?.name}>
                                {action.typed_value ? `"${action.typed_value}"` : (action.target?.name || 'Control')}
                              </span>
                            </div>
                            <div className="col-span-2 truncate text-cyan-300 text-[10px]">
                              {action.correlation?.inferred_field_name || (isType ? 'record.field' : 'action.click')}
                            </div>
                            <div className="col-span-2 flex justify-end">
                              {renderDocumentDataCell(rowIdx === 0)}
                            </div>
                            <div className="col-span-2 flex justify-end">
                              {hasScreenshot ? (
                                <div
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setActiveScreenshot({
                                      url: action.screenshot_path!,
                                      targetName: action.target?.name || 'Screen Capture',
                                      stepIdx: originalIdx + 1,
                                      bbox: action.bounding_box || action.target?.bounding_box
                                    });
                                  }}
                                  className="relative group/thumb w-10 h-6 rounded overflow-hidden border border-slate-700 bg-black cursor-pointer hover:border-cyan-400 transition shadow-sm shrink-0"
                                  title="Click to zoom screenshot"
                                >
                                  <img
                                    src={action.screenshot_path}
                                    alt=""
                                    className="w-full h-full object-cover object-center group-hover/thumb:scale-110 transition duration-200"
                                    loading="lazy"
                                  />
                                  <div className="absolute inset-0 bg-black/30 group-hover/thumb:bg-transparent flex items-center justify-center transition">
                                    <Eye className="w-2.5 h-2.5 text-white drop-shadow" />
                                  </div>
                                </div>
                              ) : (
                                <span className="text-[9px] text-slate-600 font-sans">—</span>
                              )}
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </>
              ) : (
                <div className="h-full flex items-center justify-center text-slate-600">
                  <span>Select a session on the left</span>
                </div>
              )}
            </div>

            {/* COLUMN 3: Compact Packed Q&A Audit Form (40% width) */}
            <div className="col-span-5 flex flex-col h-full bg-[#090d16] overflow-y-auto p-3.5 space-y-2.5">
              {selectedSession ? (
                <>
                  {/* Header Title */}
                  <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                    <div>
                      <h3 className="text-xs font-bold text-white flex items-center gap-1.5">
                        <MessageSquareQuote className="w-3.5 h-3.5 text-cyan-400" />
                        <span>Audit & Answer Questions for AI Training</span>
                      </h3>
                    </div>

                    <button
                      onClick={() => handleDeleteSession(selectedSession.session_id)}
                      className="p-1 rounded bg-red-950/30 hover:bg-red-900/50 text-red-400 border border-red-800/40 text-xs transition cursor-pointer"
                      title="Delete this session"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>

                  {/* ROW 1: 2-COLUMN GRID (Q1 Purpose & Q2 Persona) */}
                  <div className="grid grid-cols-2 gap-2">
                    {/* Q1: Workflow Category */}
                    <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 space-y-1">
                      <div className="flex items-center justify-between">
                        <label className="text-[11px] font-bold text-white flex items-center gap-1">
                          <span className="text-cyan-400 font-black">Q1:</span>
                          <span>Purpose:</span>
                        </label>
                        <button
                          onClick={() => handleOpenCategoryManager()}
                          className="text-[9px] text-indigo-400 hover:text-indigo-300 underline cursor-pointer"
                        >
                          + Categories
                        </button>
                      </div>

                      <select
                        value={workflowPurpose}
                        onChange={(e) => handleSelectCategory(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 px-2 py-1 rounded text-xs font-bold text-cyan-300 outline-none focus:border-cyan-500 cursor-pointer"
                      >
                        {categories.map((cat) => (
                          <option key={cat.id} value={cat.name} className="bg-slate-900 text-white">
                            {cat.icon} {cat.name}
                          </option>
                        ))}
                      </select>
                    </div>

                    {/* Q2: Designated Agent Persona */}
                    <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 space-y-1">
                      <label className="text-[11px] font-bold text-white flex items-center gap-1">
                        <span className="text-cyan-400 font-black">Q2:</span>
                        <span>Designated Persona:</span>
                      </label>

                      <select
                        value={agentRole}
                        onChange={(e) => {
                          if (e.target.value === '__custom__') {
                            const custom = prompt('Enter custom AI Persona role:', agentRole);
                            if (custom && custom.trim()) {
                              setAgentRole(custom.trim());
                            }
                          } else {
                            setAgentRole(e.target.value);
                          }
                        }}
                        className="w-full bg-slate-950 border border-slate-700 px-2 py-1 rounded text-xs font-bold text-indigo-300 outline-none focus:border-cyan-500 cursor-pointer"
                      >
                        {Array.from(new Set([
                          agentRole,
                          ...categories.map(c => c.default_agent_role).filter(Boolean),
                          'Invoice Entry Specialist',
                          'Sales Order Booking Agent',
                          'Inventory & GRN Receiver',
                          'Bank & Payment Voucher Auditor',
                          'Master Data & Vendor Clerk',
                          'General Data Entry Specialist',
                          'Medical Records Entry Agent',
                          'Tax & Compliance Filing Bot',
                          'HR & Employee Onboarding Assistant'
                        ])).map((persona) => (
                          <option key={persona} value={persona} className="bg-slate-900 text-white">
                            🤖 {persona}
                          </option>
                        ))}
                        <option value="__custom__" className="bg-slate-900 text-indigo-400 font-bold">
                          ✍️ + Enter Custom Persona...
                        </option>
                      </select>
                    </div>
                  </div>

                  {/* ROW 2: SOURCE DOCUMENT INSPECTION & EXTRACTION STATION */}
                  <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 space-y-2">
                    <div className="flex items-center justify-between">
                      <label className="text-[11px] font-bold text-white flex items-center gap-1.5">
                        <FileText className="w-3.5 h-3.5 text-emerald-400" />
                        <span>Source Document & OCR:</span>
                      </label>
                      <label className="flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-500/30 text-[10px] font-bold transition cursor-pointer">
                        <Plus className="w-2.5 h-2.5" />
                        <span>{isUploadingDoc ? 'Uploading...' : (attachedDocInfo ? 'Change Doc' : '📄 Attach Doc')}</span>
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.xlsx,.csv,.docx,.txt"
                          className="hidden"
                          onChange={(e) => {
                            if (e.target.files && e.target.files[0]) {
                              handleUploadDocumentToSession(e.target.files[0]);
                            }
                          }}
                        />
                      </label>
                    </div>

                    {attachedDocInfo ? (
                      <div className="space-y-2">
                        {/* File Meta Pill */}
                        <div className="p-2 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                          <div className="flex items-center gap-1.5 truncate">
                            <span className="px-1 py-0.2 rounded bg-emerald-500/20 text-emerald-400 font-mono text-[9px] font-bold">
                              {attachedDocInfo.file_type || 'DOC'}
                            </span>
                            <span className="text-[11px] font-mono font-bold text-white truncate max-w-[180px]" title={attachedDocInfo.filename}>
                              {attachedDocInfo.filename}
                            </span>
                            {attachedDocInfo.file_size_kb && (
                              <span className="text-[9px] text-slate-500 font-mono">
                                ({attachedDocInfo.file_size_kb} KB)
                              </span>
                            )}
                            {attachedDocInfo.download_url && (
                              <a
                                href={attachedDocInfo.download_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[9px] text-cyan-400 hover:underline font-semibold shrink-0"
                              >
                                Open
                              </a>
                            )}
                          </div>

                          <button
                            onClick={handleRunDocumentExtraction}
                            disabled={isExtractingDoc}
                            className="flex items-center gap-1 px-2 py-0.5 rounded bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-[10px] font-bold transition shadow-sm disabled:opacity-50 cursor-pointer shrink-0"
                          >
                            <Sparkles className={`w-2.5 h-2.5 ${isExtractingDoc ? 'animate-spin' : ''}`} />
                            <span>{isExtractingDoc ? 'Extracting...' : '⚡ Extract OCR'}</span>
                          </button>
                        </div>

                        {/* Extracted Key-Values Summary */}
                        {extractedDocData && (
                          <div className="p-2 rounded bg-emerald-950/20 border border-emerald-500/30 space-y-1.5">
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] font-bold text-emerald-300 flex items-center gap-1">
                                <CheckCircle2 className="w-3 h-3" />
                                <span>Extracted Fields:</span>
                              </span>
                              <button
                                onClick={() => setShowRawBlocks(!showRawBlocks)}
                                className="text-[9px] text-cyan-400 hover:underline font-semibold"
                              >
                                {showRawBlocks ? 'Hide Raw' : `Raw OCR (${extractedRawBlocks.length})`}
                              </button>
                            </div>

                            <div className="grid grid-cols-4 gap-1.5 text-[10px]">
                              <div className="bg-slate-950/80 p-1.5 rounded border border-slate-800/80 truncate">
                                <span className="text-[9px] text-slate-400 block">Doc #:</span>
                                <span className="font-mono text-white font-bold truncate block">
                                  {extractedDocData.invoice_number || 'N/A'}
                                </span>
                              </div>
                              <div className="bg-slate-950/80 p-1.5 rounded border border-slate-800/80 truncate">
                                <span className="text-[9px] text-slate-400 block">Date:</span>
                                <span className="font-mono text-white font-bold truncate block">
                                  {extractedDocData.invoice_date || 'N/A'}
                                </span>
                              </div>
                              <div className="bg-slate-950/80 p-1.5 rounded border border-slate-800/80 truncate">
                                <span className="text-[9px] text-slate-400 block">Party:</span>
                                <span className="font-mono text-white font-bold truncate block">
                                  {extractedDocData.vendor?.name || 'N/A'}
                                </span>
                              </div>
                              <div className="bg-slate-950/80 p-1.5 rounded border border-slate-800/80 truncate">
                                <span className="text-[9px] text-slate-400 block">Total:</span>
                                <span className="font-mono text-emerald-400 font-bold truncate block">
                                  {extractedDocData.grand_total ? `${extractedDocData.currency || ''} ${extractedDocData.grand_total}` : 'N/A'}
                                </span>
                              </div>
                            </div>

                            {/* Raw OCR Blocks Drawer */}
                            {showRawBlocks && extractedRawBlocks.length > 0 && (
                              <div className="mt-1 p-1.5 rounded bg-slate-950 border border-slate-800 max-h-28 overflow-y-auto font-mono text-[9px] space-y-0.5">
                                {extractedRawBlocks.map((block, bIdx) => (
                                  <div key={bIdx} className="px-1 py-0.5 bg-slate-900 rounded text-slate-300 truncate">
                                    {block}
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ) : (
                      <p className="text-[10px] text-slate-400">
                        Attach the source document (PDF, Excel, Scan) to inspect text blocks and cross-correlate.
                      </p>
                    )}
                  </div>

                  {/* ROW 3: Q3 Detailed Job Instructions & Prompt */}
                  <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 space-y-1">
                    <label className="text-[11px] font-bold text-white flex items-center gap-1">
                      <span className="text-cyan-400 font-black">Q3:</span>
                      <span>Detailed Business Instructions:</span>
                    </label>

                    <textarea
                      rows={2}
                      value={jobInstructions}
                      onChange={(e) => setJobInstructions(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 p-2 rounded text-[11px] text-cyan-300 font-sans leading-snug outline-none focus:border-cyan-500 resize-y placeholder:text-slate-600"
                      placeholder="e.g. Read document, enter header and line items, click Save."
                    />
                  </div>

                  {/* ROW 4: Q4 Direct Field Mapping Table */}
                  <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 space-y-1.5">
                    <label className="text-[11px] font-bold text-white flex items-center gap-1">
                      <span className="text-cyan-400 font-black">Q4:</span>
                      <span>Field Mappings:</span>
                    </label>

                    <div className="space-y-1 max-h-48 overflow-y-auto">
                      {keyTypedActions.length === 0 ? (
                        <p className="text-[10px] text-slate-500 italic">No typed text inputs in this session.</p>
                      ) : (
                        keyTypedActions.map(({ action, originalIdx }) => {
                          const isType = action.type === 'type_text';
                          const isSave = action.type === 'click_save';
                          const currentField = action.correlation?.inferred_field_name || (isSave ? 'action.click_save' : (isType ? 'record.custom_field' : 'noise.ignore'));

                          return (
                            <div
                              key={originalIdx}
                              className="p-1.5 rounded bg-slate-950 border border-slate-800 flex items-center justify-between gap-2 text-[11px]"
                            >
                              <div className="flex-1 truncate">
                                <span className="font-mono text-white font-bold text-[11px] truncate block">
                                  {action.typed_value ? `"${action.typed_value}"` : 'Save Button'}
                                </span>
                              </div>

                              <div className="w-40 shrink-0">
                                <select
                                  value={fieldPresets.some(p => p.value === currentField) ? currentField : 'custom'}
                                  onChange={(e) => {
                                    const selectedPreset = fieldPresets.find(p => p.value === e.target.value);
                                    const updated = [...editableActions];
                                    if (!updated[originalIdx].correlation) {
                                      updated[originalIdx].correlation = {
                                        source_value: action.typed_value || '',
                                        inferred_field_name: e.target.value,
                                        match_type: 'exact',
                                        transform_rule: selectedPreset?.rule || 'Direct Value',
                                        confidence: 0.95
                                      };
                                    } else {
                                      updated[originalIdx].correlation!.inferred_field_name = e.target.value;
                                      if (selectedPreset) {
                                        updated[originalIdx].correlation!.transform_rule = selectedPreset.rule;
                                      }
                                    }
                                    setEditableActions(updated);
                                  }}
                                  className="w-full bg-slate-900 border border-slate-700 px-1.5 py-0.5 rounded text-[10px] font-semibold text-cyan-300 outline-none cursor-pointer"
                                >
                                  {fieldPresets.map((preset) => (
                                    <option key={preset.value} value={preset.value} className="bg-slate-900 text-white">
                                      {preset.label}
                                    </option>
                                  ))}
                                </select>
                              </div>
                            </div>
                          );
                        })
                      )}
                    </div>
                  </div>

                  {/* ROW 5: COMPACT FOOTER BAR (Q5 Noise Purge + Submit) */}
                  <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 flex items-center justify-between gap-3">
                    <label className="flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={autoPurgeNoiseOnApprove}
                        onChange={(e) => setAutoPurgeNoiseOnApprove(e.target.checked)}
                        className="w-3.5 h-3.5 rounded text-cyan-500 bg-slate-950 border-slate-700 cursor-pointer"
                      />
                      <span className="text-[11px] font-bold text-emerald-400">Auto-Purge {noiseCount} Noise Clicks</span>
                    </label>

                    <button
                      onClick={handleSubmitSessionToPool}
                      disabled={isSavingSession}
                      className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-gradient-to-r from-emerald-600 via-teal-600 to-emerald-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-xs shadow-md shadow-emerald-600/30 transition active:scale-[0.98] cursor-pointer shrink-0"
                    >
                      <CheckCheck className="w-4 h-4" />
                      <span>{isSavingSession ? 'Saving...' : '✅ Save & Submit'}</span>
                    </button>
                  </div>
                </>
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-center text-slate-500">
                  <Brain className="w-8 h-8 text-slate-700 mb-2" />
                  <p className="text-xs text-slate-400">Select a session on the left to review questions and answers.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* STAGE 2: TRAINING POOL & BATCH CURATION                                   */}
        {/* ========================================================================= */}
        {activeStage === 'stage2_pool' && (
          <div className="h-full flex flex-col p-6 space-y-4 overflow-y-auto max-w-5xl mx-auto">
            <div className="grid grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Approved in Pool</span>
                <div className="text-2xl font-black text-emerald-400 mt-1">{approvedCount}</div>
                <span className="text-[10px] text-slate-500">Ready for AI fine-tuning</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Selected for Batch</span>
                <div className="text-2xl font-black text-cyan-400 mt-1">{selectedBatchIds.length}</div>
                <span className="text-[10px] text-slate-500">Active batch size</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Convergence Stage</span>
                <div className="text-sm font-bold text-white mt-1 truncate">
                  {policyResult?.progression_stage || 'Discovery Phase'}
                </div>
                <span className="text-[10px] text-slate-500">Field consistency</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Overall Confidence</span>
                <div className="text-2xl font-black text-indigo-400 mt-1 font-mono">
                  {Math.round((policyResult?.overall_confidence ?? 0) * 100)}%
                </div>
                <span className="text-[10px] text-slate-500">Statistical reliability</span>
              </div>
            </div>

            <div className="flex-1 bg-slate-900/60 rounded-xl border border-slate-800 overflow-hidden flex flex-col">
              <div className="h-10 px-4 border-b border-slate-800 bg-slate-950/80 flex items-center justify-between shrink-0">
                <div className="flex items-center gap-3">
                  <button
                    onClick={() => {
                      if (selectedBatchIds.length === observations.length) {
                        setSelectedBatchIds([]);
                      } else {
                        setSelectedBatchIds(observations.map(o => o.session_id));
                      }
                    }}
                    className="flex items-center gap-1.5 text-xs text-cyan-300 font-semibold cursor-pointer"
                  >
                    {selectedBatchIds.length === observations.length ? (
                      <CheckSquare className="w-4 h-4 text-cyan-400" />
                    ) : (
                      <Square className="w-4 h-4 text-slate-500" />
                    )}
                    <span>Select All ({observations.length})</span>
                  </button>
                  <span className="text-slate-600">|</span>
                  <span className="text-xs text-slate-400">Curate training batch sessions</span>
                </div>

                <button
                  onClick={() => setActiveStage('stage3_train')}
                  disabled={selectedBatchIds.length === 0}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-md shadow-blue-600/30 transition active:scale-95 disabled:opacity-50 cursor-pointer"
                >
                  <span>Submit Batch to Model Trainer</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="flex-1 overflow-y-auto">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-slate-950/90 text-slate-400 text-[10px] uppercase font-bold border-b border-slate-800 sticky top-0">
                    <tr>
                      <th className="py-2.5 px-3 w-8"></th>
                      <th className="py-2.5 px-3">Session ID</th>
                      <th className="py-2.5 px-3">Workflow Purpose</th>
                      <th className="py-2.5 px-3">Assigned Agent Role</th>
                      <th className="py-2.5 px-3">Target ERP</th>
                      <th className="py-2.5 px-3 text-center">Actions</th>
                      <th className="py-2.5 px-3 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                    {observations.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="py-12 text-center text-slate-500 font-sans">
                          No sessions recorded in database.
                        </td>
                      </tr>
                    ) : (
                      observations.map((s) => {
                        const isSelected = selectedBatchIds.includes(s.session_id);
                        const isApproved = s.status === 'approved' || s.status === 'trained';
                        return (
                          <tr
                            key={s.session_id}
                            onClick={() => {
                              setSelectedBatchIds((prev) =>
                                prev.includes(s.session_id)
                                  ? prev.filter((id) => id !== s.session_id)
                                  : [...prev, s.session_id]
                              );
                            }}
                            className={`cursor-pointer transition ${
                              isSelected ? 'bg-blue-950/30' : 'hover:bg-slate-800/30'
                            }`}
                          >
                            <td className="py-2.5 px-3 text-center" onClick={(e) => e.stopPropagation()}>
                              <input
                                type="checkbox"
                                checked={isSelected}
                                onChange={(e) => {
                                  setSelectedBatchIds((prev) =>
                                    e.target.checked
                                      ? [...prev, s.session_id]
                                      : prev.filter((id) => id !== s.session_id)
                                  );
                                }}
                                className="rounded bg-slate-900 border-slate-700 text-cyan-500 cursor-pointer"
                              />
                            </td>
                            <td className="py-2.5 px-3 font-semibold text-white">{s.session_id}</td>
                            <td className="py-2.5 px-3 font-sans text-cyan-300">{s.workflow_purpose || 'Purchase Invoice Entry'}</td>
                            <td className="py-2.5 px-3 font-sans text-slate-300">{s.agent_role || 'Invoice Entry Specialist'}</td>
                            <td className="py-2.5 px-3 font-sans text-slate-400">{s.target_window ? s.target_window.split(' - ')[0] : 'ERP'}</td>
                            <td className="py-2.5 px-3 text-center text-slate-400">{s.total_actions}</td>
                            <td className="py-2.5 px-3 text-right font-sans">
                              {isApproved ? (
                                <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-[10px] font-bold">
                                  Approved
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/30 text-[10px]">
                                  Pending Review
                                </span>
                              )}
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* STAGE 3: AI MODEL TRAINER & SYNTHESIS EXECUTION                           */}
        {/* ========================================================================= */}
        {activeStage === 'stage3_train' && (
          <div className="h-full flex flex-col p-6 space-y-4 overflow-y-auto max-w-5xl mx-auto">
            <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 flex items-center justify-between">
              <div className="space-y-1">
                <span className="text-[10px] font-bold text-purple-400 uppercase tracking-wider">AI Model & Policy Compiler</span>
                <h3 className="text-sm font-bold text-white">
                  Train Autonomous Agent on {selectedBatchIds.length} Verified Human Sessions
                </h3>
                <p className="text-xs text-slate-400">
                  Compiles reproducible UI Automation recipes and prepares Vision-Language dataset.
                </p>
              </div>

              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1.5 bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs">
                  <Cpu className="w-4 h-4 text-purple-400" />
                  <select
                    value={targetModel}
                    onChange={(e) => setTargetModel(e.target.value)}
                    className="bg-transparent text-white font-semibold outline-none cursor-pointer"
                  >
                    <option value="qwen2.5-vl:latest" className="bg-slate-900 text-white">Qwen2.5-VL:latest (Vision AI)</option>
                    <option value="llama3.2-vision:latest" className="bg-slate-900 text-white">Llama-3.2-Vision (Local)</option>
                    <option value="juno-rda-synthesizer" className="bg-slate-900 text-white">Juno RDA Policy Synthesizer</option>
                  </select>
                </div>

                <button
                  onClick={handleStartModelTraining}
                  disabled={isTrainingModel || selectedBatchIds.length === 0}
                  className="flex items-center gap-2 px-5 py-2 rounded-lg bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold text-xs shadow-lg shadow-purple-600/30 transition active:scale-95 disabled:opacity-50 cursor-pointer"
                >
                  <Sparkles className={`w-4 h-4 ${isTrainingModel ? 'animate-spin' : ''}`} />
                  <span>{isTrainingModel ? 'Training Model...' : '⚡ Start Model Training'}</span>
                </button>
              </div>
            </div>

            <div className="flex-1 bg-[#050810] rounded-xl border border-slate-800 overflow-hidden flex flex-col min-h-[300px]">
              <div className="h-9 px-4 border-b border-slate-800 bg-slate-950 flex items-center justify-between shrink-0">
                <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
                  <Terminal className="w-3.5 h-3.5 text-purple-400" />
                  <span>Training Output Console</span>
                </div>
                {isTrainingModel && (
                  <span className="text-[11px] text-purple-300 font-mono flex items-center gap-1.5 animate-pulse">
                    <Activity className="w-3 h-3" /> Training in progress ({trainingProgress}%)...
                  </span>
                )}
              </div>

              {isTrainingModel && (
                <div className="w-full bg-slate-900 h-1">
                  <div
                    className="bg-gradient-to-r from-cyan-500 via-indigo-500 to-purple-500 h-full transition-all duration-300"
                    style={{ width: `${trainingProgress}%` }}
                  />
                </div>
              )}

              <div className="flex-1 p-4 font-mono text-xs overflow-y-auto space-y-1 text-slate-300">
                {trainingLogs.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-slate-600 font-sans">
                    <Sparkles className="w-8 h-8 text-slate-800 mb-2" />
                    <span>Click "Start Model Training" to compile autonomous policy and train agent.</span>
                  </div>
                ) : (
                  trainingLogs.map((log, idx) => (
                    <div key={idx} className="leading-relaxed">
                      {log.startsWith('✨') || log.startsWith('📈') || log.startsWith('📦') ? (
                        <span className="text-cyan-300 font-semibold">{log}</span>
                      ) : log.startsWith('[4/4]') ? (
                        <span className="text-emerald-400 font-bold">{log}</span>
                      ) : (
                        <span>{log}</span>
                      )}
                    </div>
                  ))
                )}
              </div>

              {trainingCompleted && (
                <div className="p-3 bg-slate-950 border-t border-slate-800 flex items-center justify-between px-4">
                  <span className="text-xs font-bold text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" /> Ready for Autonomous Deployment!
                  </span>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={handleRunSandbox}
                      className="flex items-center gap-1 px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs transition cursor-pointer"
                    >
                      <Play className="w-3 h-3 fill-current" />
                      <span>Test Trained Policy on Sandbox</span>
                    </button>

                    <button
                      onClick={handleExportDataset}
                      className="flex items-center gap-1 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-slate-700 font-semibold text-xs transition cursor-pointer"
                    >
                      <Download className="w-3 h-3" />
                      <span>Download Bundle (.ZIP)</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* CATEGORY MANAGER MODAL */}
      {isCategoryModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-md flex items-center justify-center p-6">
          <div className="w-full max-w-4xl bg-[#0d1322] border border-slate-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
            <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-950 px-6 shrink-0">
              <div className="flex items-center gap-2.5">
                <Tag className="w-5 h-5 text-indigo-400" />
                <div>
                  <h3 className="text-sm font-bold text-white">
                    Workflow Categories & Job Prompt Manager
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Add, edit, or customize ERP workflow types and write detailed business instructions for AI agents.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setIsCategoryModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 grid grid-cols-12 overflow-hidden divide-x divide-slate-800">
              <div className="col-span-5 flex flex-col h-full bg-[#0a0e18] overflow-hidden">
                <div className="p-3 border-b border-slate-800 flex items-center justify-between bg-slate-950">
                  <span className="text-[11px] font-bold text-slate-300 uppercase">Existing Categories</span>
                  <button
                    onClick={() => handleOpenCategoryManager()}
                    className="flex items-center gap-1 px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] font-bold transition cursor-pointer"
                  >
                    <Plus className="w-3 h-3" />
                    <span>Add New</span>
                  </button>
                </div>

                <div className="flex-1 overflow-y-auto divide-y divide-slate-800/60 p-2 space-y-1">
                  {categories.map((cat) => {
                    const isSelected = editingCategory?.id === cat.id;
                    return (
                      <div
                        key={cat.id}
                        onClick={() => handleOpenCategoryManager(cat)}
                        className={`p-2.5 rounded-lg cursor-pointer transition flex items-center justify-between ${
                          isSelected ? 'bg-indigo-950/50 border border-indigo-500/40 text-white' : 'hover:bg-slate-800/40 text-slate-300'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <span className="text-base">{cat.icon}</span>
                          <div>
                            <div className="font-semibold text-white text-xs">{cat.name}</div>
                            <div className="text-[10px] text-indigo-400">{cat.default_agent_role}</div>
                          </div>
                        </div>

                        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                          <button
                            onClick={() => handleOpenCategoryManager(cat)}
                            className="p-1 text-slate-400 hover:text-white"
                            title="Edit Category"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => handleDeleteCategory(cat.id)}
                            className="p-1 text-slate-400 hover:text-red-400"
                            title="Delete Category"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="col-span-7 flex flex-col h-full bg-[#080c15] p-5 space-y-4 overflow-y-auto">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-cyan-400" />
                    <span>{editingCategory ? `Edit Category: ${editingCategory.name}` : 'Create New Workflow Category'}</span>
                  </h4>
                </div>

                <div className="grid grid-cols-12 gap-3">
                  <div className="col-span-3 space-y-1">
                    <label className="text-[10px] uppercase font-bold text-slate-400 block">Emoji Icon</label>
                    <input
                      type="text"
                      value={newCatIcon}
                      onChange={(e) => setNewCatIcon(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-700 p-2 rounded-lg text-center text-base outline-none focus:border-cyan-500 text-white"
                      placeholder="🧾"
                    />
                  </div>

                  <div className="col-span-9 space-y-1">
                    <label className="text-[10px] uppercase font-bold text-slate-400 block">Category / Job Name</label>
                    <input
                      type="text"
                      value={newCatName}
                      onChange={(e) => setNewCatName(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-700 p-2 rounded-lg text-xs font-semibold text-white outline-none focus:border-cyan-500"
                      placeholder="e.g. Sales Order Booking"
                    />
                  </div>
                </div>

                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold text-slate-400 block">Default Designated Agent Role</label>
                  <input
                    type="text"
                    value={newCatRole}
                    onChange={(e) => setNewCatRole(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 p-2 rounded-lg text-xs font-semibold text-indigo-300 outline-none focus:border-cyan-500"
                    placeholder="e.g. Sales Order Booking Agent"
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold text-slate-400 flex items-center justify-between">
                    <span>Detailed Business Description & AI Execution Prompt:</span>
                    <span className="text-[10px] text-cyan-400 font-normal">What the agent should do</span>
                  </label>
                  <textarea
                    rows={4}
                    value={newCatDesc}
                    onChange={(e) => setNewCatDesc(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 p-3 rounded-lg text-xs text-cyan-300 font-sans leading-relaxed outline-none focus:border-cyan-500 resize-y placeholder:text-slate-600"
                    placeholder="Write detailed instructions for this category (e.g. 'Extract customer purchase order, match party ledger in Marg ERP, enter item barcodes, enter discount, and press Save.')..."
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-[10px] uppercase font-bold text-slate-400 block">Expected Key ERP Fields (Comma-separated)</label>
                  <input
                    type="text"
                    value={newCatFields}
                    onChange={(e) => setNewCatFields(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 p-2 rounded-lg text-xs font-mono text-emerald-300 outline-none focus:border-cyan-500"
                    placeholder="order_number, order_date, customer_name, grand_total"
                  />
                </div>

                <div className="pt-3 flex items-center justify-end gap-2 border-t border-slate-800">
                  <button
                    onClick={() => setIsCategoryModalOpen(false)}
                    className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:text-white text-xs font-semibold"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleSaveCategory}
                    className="flex items-center gap-1.5 px-5 py-2 rounded-lg bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-bold text-xs shadow-md shadow-indigo-600/30 transition cursor-pointer"
                  >
                    <Check className="w-4 h-4" />
                    <span>Save Category</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SCREENSHOT PREVIEW MODAL */}
      {activeScreenshot && (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-md flex items-center justify-center p-6">
          <div className="w-full max-w-4xl bg-[#0d131f] border border-slate-800 rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
            <div className="h-10 border-b border-slate-800 flex items-center justify-between bg-slate-950 px-4">
              <div className="flex items-center gap-2">
                <Target className="w-3.5 h-3.5 text-cyan-400" />
                <h3 className="text-xs font-bold text-white">
                  Step #{activeScreenshot.stepIdx} Screen Capture ({activeScreenshot.targetName || 'Action'})
                </h3>
              </div>
              <button
                onClick={() => setActiveScreenshot(null)}
                className="p-1 rounded text-slate-400 hover:text-white hover:bg-slate-800 transition cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 p-4 overflow-auto flex items-center justify-center bg-[#070a10]">
              <img
                src={activeScreenshot.url}
                alt="Step Screen Capture"
                className="max-h-[70vh] max-w-full rounded-lg border border-slate-800 shadow-xl object-contain"
              />
            </div>

            <div className="h-9 bg-slate-950 border-t border-slate-800 flex items-center justify-between px-4 text-[11px] text-slate-400">
              <span className="font-mono">{activeScreenshot.url}</span>
              <a
                href={activeScreenshot.url}
                target="_blank"
                rel="noreferrer"
                className="text-cyan-400 hover:underline font-semibold"
              >
                Open Full Resolution
              </a>
            </div>
          </div>
        </div>
      )}

      {/* DATASET EXPORT RESULT MODAL */}
      {exportResult && (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-md flex items-center justify-center p-6">
          <div className="w-full max-w-md bg-[#0d131f] border border-slate-800 rounded-xl shadow-2xl overflow-hidden flex flex-col p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-emerald-400 font-bold text-xs">
                <CheckCircle2 className="w-4 h-4" />
                <span>AI Vision-Language Dataset Ready</span>
              </div>
              <button onClick={() => setExportResult(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-[11px] text-slate-300">
              Cleaned dataset compiled without garbage clicks or OS system noise. Ready for multimodal fine-tuning.
            </p>

            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-1.5 text-xs font-mono">
              <div className="flex justify-between text-slate-400">
                <span>Curated Samples:</span>
                <span className="font-bold text-white">{exportResult.total_samples}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Garbage Filtered:</span>
                <span className="font-bold text-amber-400">{exportResult.total_garbage_filtered}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Bundle Size:</span>
                <span className="text-cyan-300">{exportResult.file_size_kb} KB</span>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                onClick={() => setExportResult(null)}
                className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white text-xs font-semibold cursor-pointer"
              >
                Close
              </button>
              <a
                href={exportResult.download_url}
                download
                className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white text-xs font-bold shadow-md shadow-cyan-500/25 cursor-pointer"
              >
                <Download className="w-3 h-3" />
                <span>Download Training Bundle (.ZIP)</span>
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
