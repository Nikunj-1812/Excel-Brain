-- Business AI Operating System Database Schema Migration

-- Businesses Table
CREATE TABLE IF NOT EXISTS public.businesses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  category TEXT DEFAULT 'general',
  is_active BOOLEAN DEFAULT true,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Business Brain Table (Tenant Memory)
CREATE TABLE IF NOT EXISTS public.business_brain (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE UNIQUE,
  identity TEXT,
  brand_voice TEXT,
  tone TEXT DEFAULT 'professional',
  target_audience TEXT,
  primary_language TEXT DEFAULT 'English',
  brand_colors JSONB DEFAULT '[]'::jsonb,
  operating_hours TEXT,
  location TEXT,
  business_rules JSONB DEFAULT '[]'::jsonb,
  content_preferences JSONB DEFAULT '{}'::jsonb,
  reference_docs JSONB DEFAULT '[]'::jsonb,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Content Items & Lifecycle Table
CREATE TABLE IF NOT EXISTS public.content_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  channel TEXT NOT NULL, -- instagram | facebook | twitter | reddit | email | whatsapp
  content_type TEXT NOT NULL,
  title TEXT,
  body TEXT NOT NULL,
  media_urls JSONB DEFAULT '[]'::jsonb,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'scheduled', 'published', 'failed', 'failed_max_attempts')),
  attempt_count INT DEFAULT 1,
  scheduled_at TIMESTAMP WITH TIME ZONE,
  published_at TIMESTAMP WITH TIME ZONE,
  rejection_reason TEXT,
  trust_score_at_generation FLOAT,
  risk_level TEXT DEFAULT 'low', -- low | medium | high
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Scoped Trust Scores Table
CREATE TABLE IF NOT EXISTS public.trust_scores (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  channel TEXT NOT NULL,
  content_type TEXT NOT NULL,
  score FLOAT DEFAULT 0.5 CHECK (score >= 0.0 AND score <= 1.0),
  autonomy_mode TEXT DEFAULT 'MANUAL' CHECK (autonomy_mode IN ('MANUAL', 'SEMI_AUTONOMOUS', 'AUTONOMOUS')),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  UNIQUE(business_id, channel, content_type)
);

-- WhatsApp Messages Table
CREATE TABLE IF NOT EXISTS public.whatsapp_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  event_id TEXT UNIQUE,
  sender_phone TEXT NOT NULL,
  message_body TEXT,
  direction TEXT CHECK (direction IN ('inbound', 'outbound')),
  ai_reply TEXT,
  status TEXT DEFAULT 'received',
  is_duplicate BOOLEAN DEFAULT false,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Email Messages Table
CREATE TABLE IF NOT EXISTS public.email_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  thread_id TEXT,
  sender TEXT NOT NULL,
  recipient TEXT NOT NULL,
  subject TEXT,
  body TEXT,
  priority TEXT DEFAULT 'normal',
  risk_level TEXT DEFAULT 'low',
  status TEXT DEFAULT 'received',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Structured Audit Logs Table
CREATE TABLE IF NOT EXISTS public.audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  resource TEXT NOT NULL,
  status TEXT NOT NULL,
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Usage & Token Tracking Table
CREATE TABLE IF NOT EXISTS public.usage_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  prompt_tokens INT DEFAULT 0,
  completion_tokens INT DEFAULT 0,
  total_tokens INT DEFAULT 0,
  post_count_increment INT DEFAULT 0,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Kill Switches Table
CREATE TABLE IF NOT EXISTS public.kill_switches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID REFERENCES public.businesses(id) ON DELETE CASCADE UNIQUE,
  is_active BOOLEAN DEFAULT false,
  reason TEXT,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance & tenant isolation
CREATE INDEX IF NOT EXISTS idx_business_brain_bus_id ON public.business_brain(business_id);
CREATE INDEX IF NOT EXISTS idx_content_items_bus_id ON public.content_items(business_id);
CREATE INDEX IF NOT EXISTS idx_trust_scores_bus_id ON public.trust_scores(business_id);
CREATE INDEX IF NOT EXISTS idx_whatsapp_bus_id ON public.whatsapp_messages(business_id);
CREATE INDEX IF NOT EXISTS idx_email_bus_id ON public.email_messages(business_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_bus_id ON public.audit_logs(business_id);
CREATE INDEX IF NOT EXISTS idx_usage_logs_bus_id ON public.usage_logs(business_id);

-- Supabase RLS Policies (Tenant Isolation)
ALTER TABLE public.businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.business_brain ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.content_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.trust_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.whatsapp_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.email_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kill_switches ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users access own businesses" ON public.businesses
  FOR ALL USING (auth.uid() = owner_id);

CREATE POLICY "Tenant isolation for business_brain" ON public.business_brain
  FOR ALL USING (business_id IN (SELECT id FROM public.businesses WHERE owner_id = auth.uid()));

CREATE POLICY "Tenant isolation for content_items" ON public.content_items
  FOR ALL USING (business_id IN (SELECT id FROM public.businesses WHERE owner_id = auth.uid()));
