export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
}

export interface AuthUser {
  id: string;
  email: string;
  name: string;
  role: string;
  preferences: Record<string, unknown>;
}

export interface AuthResponse {
  token: string;
  user: AuthUser;
}

export interface InquiryRecord {
  id: string;
  name: string;
  official_email: string;
  institution: string;
  designation: string;
  consent_given: boolean;
  communication_preference: boolean;
  analysis_id?: string | null;
  created_at: string;
}

export interface SavedAnalysis {
  id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AdminMetrics {
  total_analyses: number;
  total_users: number;
  total_inquiries: number;
  monthly_users: { month: string; count: number }[];
  top_institutions: { institution: string; count: number }[];
  most_active_users: { name: string; email: string; analysis_count: number }[];
}

const authHeaders = (): HeadersInit => {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("placement_auth_token") : null;
  return token ? { Authorization: "Bearer " + token } : {};
};

export async function getCurrentUser(): Promise<AuthUser | null> {
  if (typeof window === "undefined") return null;
  const token = window.localStorage.getItem("placement_auth_token");
  if (!token) return null;

  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
      headers: { ...authHeaders(), Accept: "application/json" },
    });
    if (response.ok) return response.json();
  } catch (error: unknown) {
    console.warn("Unable to restore the saved session.", error);
  }

  // Treat expired tokens and temporarily unavailable backends as signed-out state.
  if (window.localStorage.getItem("placement_auth_token") === token) {
    window.localStorage.removeItem("placement_auth_token");
  }
  return null;
}

export async function registerUser(name: string, email: string, password: string): Promise<AuthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ name, email, password }),
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Registration failed");
  }
  return response.json();
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Login failed");
  }
  return response.json();
}

export async function getAdminInquiries(): Promise<InquiryRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/inquiries`, { headers: { ...authHeaders(), Accept: "application/json" } });
  if (!response.ok) throw new Error("Administrator access required.");
  return response.json();
}

export async function getSavedAnalyses(): Promise<SavedAnalysis[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/analyses`, { headers: { ...authHeaders(), Accept: "application/json" } });
  if (!response.ok) throw new Error("Unable to load saved analyses.");
  return response.json();
}

export async function getAdminMetrics(): Promise<AdminMetrics> {
  const response = await fetch(`${API_BASE_URL}/api/v1/admin/metrics`, {
    headers: { ...authHeaders(), Accept: "application/json" },
  });
  if (!response.ok) throw new Error("Unable to load administrator metrics.");
  return response.json();
}

export interface UploadResponse {
  analysis_id: string;
  file_id: string;
  filename: string;
  file_size: number;
  mime_type: string;
  sheet_names: string[];
  primary_sheet: string;
  status: string;
  message: string;
}

export interface DatasetColumnInfo {
  source_name: string;
  reconstructed_name?: string | null;
  normalized_name: string;
  canonical_field: string | null;
  confidence_score: number;
  is_ambiguous: boolean;
  sample_values: (string | number | boolean | null)[];
  inferred_type?: string | null;
  profiling_info?: Record<string, any> | null;
  match_evidence?: {
    header_evidence?: string | null;
    profile_evidence?: string[];
    source?: string;
    competing_candidates?: Array<{ canonical_field: string; score: number }>;
    warnings?: string[];
  } | null;
  competing_candidates?: Array<{ canonical_field: string; score: number }>;
  warnings?: string[];
}

export interface MappingResponse {
  analysis_id: string;
  sheet_name: string;
  sheet_classification?: string | null;
  total_columns?: number;
  column_count?: number;
  row_count?: number;
  header_row_index?: number;
  mapped_columns_count?: number;
  is_valid?: boolean;
  columns: DatasetColumnInfo[];
  canonical_options?: Record<string, string>;
  canonical_fields?: string[];
  institution_profile_applied?: string | null;
}

export interface JobStatusResponse {
  analysis_id: string;
  job_id: string;
  status: "QUEUED" | "PROCESSING" | "COMPLETED" | "FAILED";
  progress_percentage: number;
  current_stage: string;
  stage_message: string;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface OverviewKPIs {
  total_students: number;
  eligible_students: number;
  eligibility_determinable: boolean;
  eligibility_note?: string | null;
  placed_students: number;
  unplaced_students: number;
  placement_percentage: number;
  placed_with_package_count: number;
  average_package?: number | null;
  median_package?: number | null;
  highest_package?: number | null;
  lowest_package?: number | null;
}

export interface TopRecruiterItem {
  company_name: string;
  hires_count: number;
}

export interface TopStudentItem {
  student_name?: string | null;
  student_identifier?: string | null;
  department?: string | null;
  company_name?: string | null;
  package_value: number;
}

export interface DepartmentMetric {
  department: string;
  total_students: number;
  placed_students: number;
  unplaced_students: number;
  placement_percentage: number;
  placed_with_package_count: number;
  average_package?: number | null;
  median_package?: number | null;
  highest_package?: number | null;
  lowest_package?: number | null;
  top_recruiters: TopRecruiterItem[];
}

export interface RecruiterMetric {
  company_name: string;
  hires_count: number;
  placement_contribution_pct: number;
  average_package?: number | null;
  highest_package?: number | null;
  departments_hired_from: string[];
}

export interface PeriodTrendItem {
  period: string;
  total_students: number;
  placed_students: number;
  placement_percentage: number;
  average_package?: number | null;
  highest_package?: number | null;
}

export interface TrendAnalysisResult {
  is_available: boolean;
  reason?: string | null;
  periods: PeriodTrendItem[];
}

export interface MissingDataField {
  field: string;
  missing_count: number;
  present_count: number;
  coverage_percentage: number;
}

export interface AnomalyItem {
  id: string;
  category: string;
  description: string;
  affected_value?: string | null;
  student_reference?: string | null;
}

export interface AnalysisResultsResponse {
  analysis_id: string;
  title: string;
  status: string;
  kpis: OverviewKPIs;
  departments: DepartmentMetric[];
  recruiters: RecruiterMetric[];
  trend_analysis: TrendAnalysisResult;
  missing_data_summary: MissingDataField[];
  anomalies: AnomalyItem[];
}

export interface ValidationIssueItem {
  severity: "INFO" | "WARNING" | "ERROR";
  type: string;
  field?: string | null;
  affected_records: number;
  message: string;
  sheet_name?: string | null;
  affected_rows?: number[];
  sample_details?: Record<string, unknown>[];
}

export interface ValidationResponse {
  analysis_id: string;
  has_blocking_errors: boolean;
  total_issues: number;
  error_count: number;
  warning_count: number;
  info_count: number;
  issues: ValidationIssueItem[];
  field_coverage: MissingDataField[];
}

export interface LeadCreateRequest {
  name: string;
  official_email: string;
  institution: string;
  designation: string;
  analysis_id?: string | null;
  consent_given: boolean;
  communication_preference: boolean;
}

export interface LeadResponse {
  id: string;
  name: string;
  official_email: string;
  institution: string;
  designation: string;
  created_at: string;
  message: string;
}

export interface NarrativeInsightsResponse {
  analysis_id: string;
  executive_summary: string;
  institutional_strengths: string[];
  vulnerability_areas: string[];
  strategic_recommendations: string[];
  provider_used: string;
  generated_at: string;
  disclaimer: string;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function checkBackendHealth(): Promise<{
  ok: boolean;
  data?: HealthResponse;
  error?: string;
  latencyMs?: number;
}> {
  const startTime = Date.now();
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    const latencyMs = Date.now() - startTime;
    if (!response.ok) {
      return { ok: false, latencyMs, error: `HTTP ${response.status} ${response.statusText}` };
    }
    const data: HealthResponse = await response.json();
    return { ok: true, latencyMs, data };
  } catch (err: unknown) {
    const latencyMs = Date.now() - startTime;
    const message = err instanceof Error ? err.message : "Failed to connect to backend server";
    return { ok: false, latencyMs, error: message };
  }
}

export async function uploadSpreadsheet(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/v1/uploads`, {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Upload failed");
  }

  return response.json();
}

export async function getColumnMapping(analysisId: string, sheetName?: string): Promise<MappingResponse> {
  const url = new URL(`${API_BASE_URL}/api/v1/analyses/${analysisId}/mapping`);
  if (sheetName) {
    url.searchParams.append("sheet_name", sheetName);
  }

  const response = await fetch(url.toString(), {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to fetch column mappings");
  }

  return response.json();
}

export async function saveColumnMapping(
  analysisId: string,
  mappings: Record<string, string | null>,
  sheetName?: string,
  institutionName?: string,
  saveAsProfile?: boolean,
  profileName?: string
): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/mapping`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({
      sheet_name: sheetName,
      mappings,
      institution_name: institutionName,
      save_as_profile: saveAsProfile,
      profile_name: profileName,
    }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to save column mappings");
  }

  return response.json();
}

export async function startProcessingJob(analysisId: string): Promise<{ analysis_id: string; job_id: string; status: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/process`, {
    method: "POST",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to start analysis job");
  }

  return response.json();
}

export async function getJobStatus(analysisId: string): Promise<JobStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/status`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to poll job status");
  }

  return response.json();
}

export async function getAnalysisResults(analysisId: string): Promise<AnalysisResultsResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/results`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to load analysis results");
  }

  return response.json();
}

export async function getValidationIssues(analysisId: string): Promise<ValidationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/validation`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to load validation issues");
  }

  return response.json();
}

export async function submitInstitutionalLead(payload: LeadCreateRequest): Promise<LeadResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/leads`, {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to submit institutional inquiry");
  }

  return response.json();
}

export async function getAnalysisNarrative(analysisId: string): Promise<NarrativeInsightsResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/narrative`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to generate narrative insights");
  }

  return response.json();
}

export async function getTopStudents(analysisId: string): Promise<TopStudentItem[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses/${analysisId}/results/top-students`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "Failed to load top students");
  }

  return response.json();
}

export function getExportPdfUrl(analysisId: string): string {
  return `${API_BASE_URL}/api/v1/analyses/${analysisId}/export/pdf`;
}

export function getExportExcelUrl(analysisId: string): string {
  return `${API_BASE_URL}/api/v1/analyses/${analysisId}/export/excel`;
}
