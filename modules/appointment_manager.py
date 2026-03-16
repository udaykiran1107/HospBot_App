import psycopg2
from datetime import date, datetime, time
from modules.db_utils import get_db_connection
from datetime import timedelta

def create_appointments_table():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS appointments (
                    id TEXT PRIMARY KEY,
                    session_id UUID,
                    doctor_name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    appointment_date DATE NOT NULL,
                    appointment_time TIME NOT NULL,
                    patient_name TEXT NOT NULL,
                    phn_number TEXT,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
        conn.commit()
    finally:
        conn.close()

def get_next_appointment_id():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id FROM appointments WHERE id LIKE 'ap-%';
            """)
            rows = cur.fetchall()
            numbers = [int(row[0].replace("ap-", "")) for row in rows if row[0].replace("ap-", "").isdigit()]
            next_number = max(numbers, default=0) + 1
            return f"ap-{next_number}"
    finally:
        conn.close()

def get_appointment_count_for_day(doctor_name, appointment_date):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM appointments
                WHERE doctor_name = %s AND appointment_date = %s;
            """, (doctor_name, appointment_date))
            count = cur.fetchone()[0]
            return count
    finally:
        conn.close()


def normalize_to_time(value):
    if isinstance(value, datetime):
        return value.time()
    elif isinstance(value, time):
        return value
    elif isinstance(value, str):
        try:
            return datetime.strptime(value, "%I:%M %p").time()
        except ValueError:
            try:
                return datetime.strptime(value, "%H:%M").time()
            except:
                raise ValueError("Invalid time format. Use HH:MM or HH:MM AM/PM")
    else:
        raise ValueError("Invalid time type passed; must be datetime, time, or string in HH:MM format.")

# def book_appointment(session_id, doctor_name, department, appointment_date, appointment_time, patient_name):
#     """Final booking function after LLM has verified availability"""
#     appointment_time = normalize_to_time(appointment_time)
#     conn = get_db_connection()
#     try:
#         with conn.cursor() as cur:
#             cur.execute("""
#                 INSERT INTO appointments (session_id, doctor_name, department, appointment_date, appointment_time, patient_name)
#                 VALUES (%s, %s, %s, %s, %s, %s);
#             """, (session_id, doctor_name, department, appointment_date, appointment_time, patient_name))
#         conn.commit()
#         return True, f"Appointment booked with {doctor_name} on {appointment_date.strftime('%Y-%m-%d')} at {appointment_time.strftime('%I:%M %p')}. Thanks, Have a nice day!"
#     finally:
#         conn.close()


def book_appointment(session_id, doctor_name, department, appointment_date, appointment_time, patient_name, phn_number):
    print(f"[BOOK_APPOINTMENT] Starting booking process...")
    print(f"[BOOK_APPOINTMENT] Inputs - Doctor: {doctor_name}, Dept: {department}, Date: {appointment_date}, Time: {appointment_time}, Patient: {patient_name}, Phone: {phn_number}")

    # Normalize the time first
    if isinstance(appointment_time, str):
        try:
            appointment_time = datetime.strptime(appointment_time, "%I:%M %p").time()
            print(f"[BOOK_APPOINTMENT] Parsed time (12hr): {appointment_time}")
        except ValueError:
            try:
                appointment_time = datetime.strptime(appointment_time, "%H:%M").time()
                print(f"[BOOK_APPOINTMENT] Parsed time (24hr): {appointment_time}")
            except:
                print(f"[BOOK_APPOINTMENT] ERROR: Invalid time format: {appointment_time}")
                return False, "Invalid time format. Please use HH:MM AM/PM format."

    appointment_time = normalize_to_time(appointment_time)
    print(f"[BOOK_APPOINTMENT] Normalized time: {appointment_time}")

    appointment_id = get_next_appointment_id()
    print(f"[BOOK_APPOINTMENT] Generated appointment ID: {appointment_id}")

    conn = None
    try:
        conn = get_db_connection()
        print(f"[BOOK_APPOINTMENT] Database connection established")

        with conn.cursor() as cur:
            print(f"[BOOK_APPOINTMENT] Executing INSERT query...")
            cur.execute("""
                INSERT INTO appointments (id, session_id, doctor_name, department, appointment_date, appointment_time, patient_name, phn_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """, (appointment_id, session_id, doctor_name, department, appointment_date, appointment_time, patient_name, phn_number))

            print(f"[BOOK_APPOINTMENT] INSERT executed, committing...")

        conn.commit()
        print(f"[BOOK_APPOINTMENT] ✅ COMMIT SUCCESSFUL!")

        success_message = f"✅ Appointment ID {appointment_id} booked with {doctor_name} on {appointment_date.strftime('%d-%m-%Y')} at {appointment_time.strftime('%I:%M %p')}. Thanks, Have a nice day!"
        print(f"[BOOK_APPOINTMENT] Returning success message")
        return True, success_message

    except Exception as e:
        print(f"[BOOK_APPOINTMENT] ❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        if conn:
            conn.rollback()
            print(f"[BOOK_APPOINTMENT] Transaction rolled back")
        return False, f"Error booking appointment: {str(e)}"
    finally:
        if conn:
            conn.close()
            print(f"[BOOK_APPOINTMENT] Database connection closed")

def get_recent_appointments_by_phone(phone_number: str, limit: int = 5):
    """
    Fetches the most recent appointment records for a given phone number.
    """
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT doctor_name, department, appointment_date, appointment_time
                FROM appointments
                WHERE phn_number = %s
                ORDER BY appointment_date DESC, appointment_time DESC
                LIMIT %s;
            """, (phone_number, limit))
            results = cur.fetchall()
            if not results:
                return "No previous appointments found for this phone number."
            
            formatted = "\n".join([
                f"- {doc} ({dept}) on {date.strftime('%d-%m-%Y')} at {time.strftime('%I:%M %p')}"
                for doc, dept, date, time in results
            ])
            return f"Here are your recent appointments:\n{formatted}"
    except Exception as e:
        print(f"[DB Error] {e}")
        return "Error fetching appointment records."
    finally:
        conn.close()


create_appointments_table()