import os
import dotenv
import psycopg
from psycopg.rows import dict_row

dotenv.load_dotenv()   

def get_db():
    conn = psycopg.connect(
        os.getenv("NEW_URL_SUPABASE"),row_factory=dict_row,    
    )
    try:
        yield conn
    finally:
        conn.close()
