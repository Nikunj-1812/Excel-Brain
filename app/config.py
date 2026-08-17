import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Supabase (DB + Storage + Auth)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", os.getenv("NEXT_PUBLIC_SUPABASE_URL", ""))
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY", ""))
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # Storage buckets
    SUPABASE_RAW_BUCKET: str = os.getenv("SUPABASE_RAW_BUCKET", "raw-sheets")
    SUPABASE_CLEANED_BUCKET: str = os.getenv("SUPABASE_CLEANED_BUCKET", "cleaned-sheets")

    # Backend
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
    BACKEND_INTERNAL_SECRET: str = os.getenv("BACKEND_INTERNAL_SECRET", "my-super-secret-random-string")

    # LLM Providers API Keys
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    MISTRAL_API_KEY: str = os.getenv("MISTRAL_API_KEY", "")

    # Model routing config
    MODEL_MAX_ATTEMPTS: int = int(os.getenv("MODEL_MAX_ATTEMPTS", "5"))
    MODEL_RETRY_PER_MODEL: int = int(os.getenv("MODEL_RETRY_PER_MODEL", "2"))

    # Q&A execution limits
    QA_EXECUTION_TIMEOUT_SECONDS: int = int(os.getenv("QA_EXECUTION_TIMEOUT_SECONDS", "5"))
    QA_MAX_RESULT_ROWS: int = int(os.getenv("QA_MAX_RESULT_ROWS", "200"))
    QA_MAX_RESULT_COLS: int = int(os.getenv("QA_MAX_RESULT_COLS", "50"))

settings = Settings()
