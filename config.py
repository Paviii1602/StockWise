import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Secret key for session signing
    SECRET_KEY = os.environ.get('SECRET_KEY', 'stockwise-super-secret-key-12345')
    
    # Database Configuration
    # If DATABASE_URL is defined (e.g. mysql+pymysql://username:password@localhost/db_name) use it.
    # Otherwise, default to SQLite in the workspace.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 
        f'sqlite:///{os.path.join(BASE_DIR, "stockwise.db")}'
    )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
