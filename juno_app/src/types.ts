export interface LineItem {
  item_code?: string;
  description: string;
  hsn_sac?: string;
  quantity: number;
  unit?: string;
  unit_price: number;
  discount_pct?: number;
  tax_rate_pct?: number;
  tax_amount?: number;
  total_amount: number;
}

export interface VendorInfo {
  name: string;
  gstin_tax_id?: string;
  address?: string;
  email?: string;
  phone?: string;
}

export interface TaxBreakdown {
  cgst?: number;
  sgst?: number;
  igst?: number;
  other_taxes?: number;
  total_tax: number;
}

export interface InvoiceSchema {
  doc_type: string;
  invoice_number: string;
  invoice_date?: string;
  due_date?: string;
  po_number?: string;
  currency: string;
  vendor: VendorInfo;
  items: LineItem[];
  subtotal: number;
  taxes: TaxBreakdown;
  round_off?: number;
  grand_total: number;
  notes?: string;
  confidence_score: number;
}

export interface IngestedDocument {
  id: string;
  file_name: string;
  file_path: string;
  file_type: string;
  file_size_bytes: number;
  source_email_id?: string;
  source_sender?: string;
  source_subject?: string;
  source_received_at?: string;
  created_at: string;
  status: string;
  error_message?: string;
  extracted_data?: InvoiceSchema;
  preview_image_path?: string;
  assigned_recipe_id?: string;
  execution_id?: string;
}

export interface ElementSelector {
  automation_id?: string;
  name?: string;
  class_name?: string;
  control_type?: string;
  window_title?: string;
  coordinates?: number[];
  timeout_seconds?: number;
}

export interface RecipeStep {
  step_id: string;
  description: string;
  action: string;
  target?: ElementSelector;
  value_template?: string;
  field_mapping_key?: string;
  grid_column_mappings?: Record<string, string>;
  keys_to_send?: string;
  delay_after_seconds: number;
  continue_on_error?: boolean;
  optional?: boolean;
}

export interface ERPRecipe {
  recipe_id: string;
  erp_name: string;
  doc_type: string;
  app_executable_path?: string;
  main_window_title: string;
  description?: string;
  version: string;
  steps: RecipeStep[];
}

export interface ExecutionLogEvent {
  type: string;
  execution_id?: string;
  step_id?: string;
  message?: string;
  completed_steps?: number;
  total_steps?: number;
  status?: string;
  error?: string;
}

// --- Shadow Learner & Correlation Engine Types ---

export interface CorrelationMatch {
  source_value: string;
  inferred_field_name: string;
  match_type: 'exact' | 'substring' | 'date_transform' | 'numeric_transform' | 'tax_split' | 'fuzzy';
  transform_rule?: string;
  confidence: number;
}

export interface ShadowAction {
  type: 'type_text' | 'click' | 'click_save';
  typed_value?: string;
  target?: {
    automation_id?: string;
    name?: string;
    control_type?: string;
    bounding_box?: number[];
  };
  target_window?: string;
  source_window?: string;
  correlation?: CorrelationMatch;
  screenshot_path?: string;
  bounding_box?: number[];
  timestamp: number;
}

export interface WorkstationInfo {
  machine_id: string;
  operator_name: string;
  session_count: number;
  last_seen: string;
}

export interface ShadowObservation {
  session_id: string;
  machine_id?: string;
  operator_name?: string;
  status?: 'pending_review' | 'approved' | 'trained';
  workflow_purpose?: string;
  agent_role?: string;
  qa_notes?: any[];
  source_window: string;
  target_window: string;
  total_actions: number;
  correlations: CorrelationMatch[];
  actions: ShadowAction[];
  confidence: number;
  created_at: string;
  attached_document?: {
    filename: string;
    file_path?: string;
    download_url?: string;
    file_size_kb?: number;
    file_type?: string;
    document_id?: string;
    is_image?: boolean;
  } | null;
}

export interface WorkflowCategory {
  id: string;
  name: string;
  icon: string;
  default_agent_role: string;
  description: string;
  expected_fields: string[];
  created_at?: string;
}

export interface ConfidenceMatrixItem {
  field_key: string;
  target_control: string;
  observed_occurrences: number;
  total_sessions: number;
  confidence: number;
  is_mandatory: boolean;
  match_type: string;
  transform_rule: string;
  sample_value?: string;
}

export interface PolicySynthesisResult {
  status: string;
  recipe?: ERPRecipe;
  overall_confidence: number;
  total_observed_sessions: number;
  progression_stage: string;
  progression_description: string;
  confidence_matrix: ConfidenceMatrixItem[];
  message?: string;
}

// --- Co-Pilot Types ---

export interface CopilotFieldPreview {
  field_name: string;
  key: string;
  value: string;
  confidence: number;
  status: 'matched' | 'missing' | 'optional';
}

export interface CopilotPreviewResult {
  status: string;
  overall_confidence: number;
  can_auto_fill: boolean;
  target_recipe_id?: string;
  target_recipe_name?: string;
  fields: CopilotFieldPreview[];
}
