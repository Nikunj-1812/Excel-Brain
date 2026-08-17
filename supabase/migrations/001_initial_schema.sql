-- Sheet Brain Initial Database Schema Migration

-- Create sheets table
CREATE TABLE IF NOT EXISTS public.sheets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
  filename TEXT NOT NULL,
  sheet_type TEXT,
  raw_storage_path TEXT NOT NULL,
  cleaned_storage_path TEXT,
  status TEXT DEFAULT 'uploaded' CHECK (status IN ('uploaded', 'cleaning', 'analyzing', 'ready', 'error')),
  error_message TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create cleaning_logs table
CREATE TABLE IF NOT EXISTS public.cleaning_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sheet_id UUID REFERENCES public.sheets(id) ON DELETE CASCADE,
  column_name TEXT,
  action TEXT,
  affected_rows INT DEFAULT 0,
  before_value TEXT,
  after_value TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create insights table
CREATE TABLE IF NOT EXISTS public.insights (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sheet_id UUID REFERENCES public.sheets(id) ON DELETE CASCADE,
  summary TEXT,
  chart_configs JSONB,
  analysis_data JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create chat_messages table
CREATE TABLE IF NOT EXISTS public.chat_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sheet_id UUID REFERENCES public.sheets(id) ON DELETE CASCADE,
  role TEXT CHECK (role IN ('user', 'assistant')),
  content TEXT,
  generated_code TEXT,
  result_data JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create model_call_logs table
CREATE TABLE IF NOT EXISTS public.model_call_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sheet_id UUID REFERENCES public.sheets(id) ON DELETE CASCADE,
  task TEXT NOT NULL,
  model_used TEXT NOT NULL,
  attempt_number INT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('success', 'rate_limited', 'timeout', 'failed')),
  error_message TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for fast lookup
CREATE INDEX IF NOT EXISTS idx_sheets_user_id ON public.sheets(user_id);
CREATE INDEX IF NOT EXISTS idx_cleaning_logs_sheet_id ON public.cleaning_logs(sheet_id);
CREATE INDEX IF NOT EXISTS idx_insights_sheet_id ON public.insights(sheet_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_sheet_id ON public.chat_messages(sheet_id);
CREATE INDEX IF NOT EXISTS idx_model_call_logs_sheet_id ON public.model_call_logs(sheet_id);

-- Storage buckets creation SQL (run in Supabase SQL Editor if buckets do not exist)
INSERT INTO storage.buckets (id, name, public)
VALUES ('raw-sheets', 'raw-sheets', false)
ON CONFLICT (id) DO NOTHING;

INSERT INTO storage.buckets (id, name, public)
VALUES ('cleaned-sheets', 'cleaned-sheets', false)
ON CONFLICT (id) DO NOTHING;
