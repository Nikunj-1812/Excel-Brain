export interface StatusResponse {
  sheet_id: string;
  filename: string;
  status: "pending" | "processing" | "cleaning" | "analyzing" | "ready" | "error";
  sheet_type?: string;
  current_node?: string;
  error_message?: string;
}

export interface ChartConfig {
  type: "line" | "bar" | "histogram" | "scatter" | "pie";
  x: string;
  y: string;
  title: string;
}

export interface CleaningLog {
  id?: string;
  column: string;
  action: string;
  affected_rows: number;
}

export interface CleaningReport {
  summary: string;
  per_column: Record<string, any>[];
  undo_payload: Record<string, any>;
}

export interface AnalysisOutput {
  trends: string[];
  outliers: Record<string, any>[];
  correlations: Record<string, any>[];
  top_performers: Record<string, any>[];
  bottom_performers: Record<string, any>[];
}

export interface DashboardResponse {
  sheet: {
    sheet_id: string;
    filename: string;
    status: string;
    sheet_type: string;
  };
  cleaning_report: CleaningReport;
  cleaning_logs: CleaningLog[];
  analysis: AnalysisOutput;
  charts: ChartConfig[];
  insights: string;
  preview: Record<string, any>[];
  columns: string[];
  dtypes: Record<string, string>;
  raw_url?: string;
  cleaned_url?: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  generated_code?: string;
  result_data?: any;
}

export interface ChatResponse {
  question: string;
  generated_code: string;
  result: any;
  answer: string;
  chat_history?: ChatMessage[];
}

const API_BASE_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

async function safeFetch(url: string, options?: RequestInit): Promise<Response> {
  try {
    return await fetch(url, options);
  } catch (err: any) {
    if (err.name === "TypeError" || err.message === "Failed to fetch") {
      throw new Error(`Unable to connect to backend service at ${API_BASE_URL}. Please ensure the Python FastAPI server is running on port 8000.`);
    }
    throw err;
  }
}

export async function uploadSheet(file: File): Promise<{ sheet_id: string; filename: string; status: string; message: string }> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await safeFetch(`${API_BASE_URL}/upload`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Upload failed" }));
    throw new Error(err.detail || "Failed to upload sheet");
  }

  return res.json();
}

export async function getStatus(sheetId: string): Promise<StatusResponse> {
  const res = await safeFetch(`${API_BASE_URL}/status/${sheetId}`, {
    cache: "no-store",
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Status check failed" }));
    throw new Error(err.detail || "Failed to fetch pipeline status");
  }

  return res.json();
}

export async function getDashboard(sheetId: string): Promise<DashboardResponse> {
  const res = await safeFetch(`${API_BASE_URL}/dashboard/${sheetId}`, {
    cache: "no-store",
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Dashboard load failed" }));
    throw new Error(err.detail || "Failed to fetch dashboard data");
  }

  return res.json();
}

export async function sendChatMessage(sheetId: string, question: string): Promise<ChatResponse> {
  const res = await safeFetch(`${API_BASE_URL}/chat/${sheetId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Chat request failed" }));
    throw new Error(err.detail || "Failed to process natural language query");
  }

  return res.json();
}

export async function undoCleaningAction(logId: string, sheetId?: string): Promise<{ message: string; sheet_id: string; status: string }> {
  const res = await safeFetch(`${API_BASE_URL}/undo/${logId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sheet_id: sheetId || "", log_id: logId }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Undo failed" }));
    throw new Error(err.detail || "Failed to revert cleaning action");
  }

  return res.json();
}
