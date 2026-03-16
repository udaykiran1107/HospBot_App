from modules.db_utils import get_db_connection
from datetime import datetime

try:
    print("Testing live database connection...")
    conn = get_db_connection()
    
    with conn.cursor() as cur:
        # Insert a test record to verify write access
        test_session_id = '00000000-0000-0000-0000-000000000001'
        test_message = f"Connection test at {datetime.now()}"
        
        cur.execute("""
            INSERT INTO chat_memory (session_id, user_input, bot_response)
            VALUES (%s, %s, %s)
            RETURNING id, timestamp;
        """, (test_session_id, test_message, "Test response"))
        
        result = cur.fetchone()
        conn.commit()
        
        print(f"✅ Successfully inserted test record!")
        print(f"   Record ID: {result[0]}")
        print(f"   Timestamp: {result[1]}")
        
        # Now read it back
        cur.execute("""
            SELECT user_input, bot_response, timestamp 
            FROM chat_memory 
            WHERE session_id = %s
            ORDER BY timestamp DESC LIMIT 1;
        """, (test_session_id,))
        
        row = cur.fetchone()
        print(f"\n✅ Successfully read back the record!")
        print(f"   User Input: {row[0]}")
        print(f"   Bot Response: {row[1]}")
        print(f"   Timestamp: {row[2]}")
        
        # Check appointments table
        cur.execute("SELECT COUNT(*) FROM appointments;")
        count = cur.fetchone()[0]
        print(f"\n📊 Current appointments in database: {count}")
        
        if count > 0:
            cur.execute("""
                SELECT id, doctor_name, patient_name, appointment_date, appointment_time 
                FROM appointments 
                ORDER BY created_at DESC LIMIT 1;
            """)
            apt = cur.fetchone()
            print(f"   Latest appointment: {apt[0]} - {apt[2]} with {apt[1]} on {apt[3]} at {apt[4]}")
    
    conn.close()
    print("\n✅ DATABASE IS CONNECTED AND WORKING!")
    
except Exception as e:
    print(f"\n❌ DATABASE CONNECTION FAILED!")
    print(f"Error: {e}")
    print("\nCheck:")
    print("1. PostgreSQL is running")
    print("2. Credentials in .env are correct")
    print("3. Database 'hospital_db' exists")
