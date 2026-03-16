from modules.db_utils import get_db_connection, initialize_database
from modules.appointment_manager import create_appointments_table

try:
    print("Testing database connection...")
    conn = get_db_connection()
    print("✓ Database connection successful!")
    
    print("\nInitializing database tables...")
    initialize_database()
    print("✓ chat_memory table created/verified")
    
    create_appointments_table()
    print("✓ appointments table created/verified")
    
    # Test query
    with conn.cursor() as cur:
        cur.execute("SELECT version();")
        version = cur.fetchone()
        print(f"\n✓ PostgreSQL version: {version[0]}")
    
    conn.close()
    print("\n✅ All database checks passed!")
    
except Exception as e:
    print(f"\n❌ Database error: {e}")
    print("\nMake sure PostgreSQL is running and credentials in .env are correct.")
