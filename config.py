import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'bloodbridge-emergency-secret-key-2026')
    SUPABASE_URL = os.environ.get('SUPABASE_URL', '').strip()
    SUPABASE_KEY = os.environ.get('SUPABASE_KEY', '').strip()
    
    # Check if Supabase credentials are configured
    IS_SUPABASE_CONFIGURED = bool(SUPABASE_URL and SUPABASE_KEY and SUPABASE_URL.startswith('http'))
    
    # SQLite fallback DB path
    SQLITE_DB_PATH = os.path.join(os.path.dirname(__file__), 'bloodbridge_local.db')

