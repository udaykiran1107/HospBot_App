import os
import uuid
import psycopg2
import json
import re
from psycopg2.extras import register_uuid
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from modules.appointment_manager import get_appointment_count_for_day, get_recent_appointments_by_phone
from modules.db_utils import get_db_connection  
from pydantic import BaseModel, Field
from typing import Optional
from dateparser import parse as parse_date
from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings  
from concurrent.futures import ProcessPoolExecutor
import threading

register_uuid()
load_dotenv()

# Singleton vectorstore instance
_vectorstore_instance = None

def get_vectorstore(path="vectorstore"):
    global _vectorstore_instance
    if _vectorstore_instance is None:
        # Use OpenAI's small embedding model
        OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
        embeddings = OpenAIEmbeddings(
            api_key=OPENAI_API_KEY,
            model="text-embedding-3-small"
        )
        _vectorstore_instance = FAISS.load_local(path, embeddings, allow_dangerous_deserialization=True)
    return _vectorstore_instance

class OutputParser(BaseModel):
    response: str = Field(description="The full response message to be sent to the user")
                          
    intent: Optional[str] = Field(default=None, description='The detected user intent, such as "book_appointment" or null.')
    entities: Optional[dict] = Field(
        default_factory=dict,
        description="Extracted structured information from the user's message, including doctor_name, department, appointment_date, patient_name, timing, phn_number.")

def create_llm_chain():
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    llm = ChatOpenAI(api_key=OPENAI_API_KEY, model="gpt-4.1-mini")
    
    prompt_template = PromptTemplate.from_template("""
    You are a helpful hospital assistant that helps users book appointments with doctors. Use the provided context, previous conversation, and appointment availability to respond accurately.

    Always behave politely and clearly and the response must me concise and short.
    ---
    **Rules**:

    1. First message:
       "Hi! Welcome to Petabytz Hospital. Can you please tell me the patient's full name?"
                                                    
    2. After receiving name, ask:
       "Are you a new patient or a returning patient?"
                                                    
    3. If user says "returning patient or returning like this":
       - Ask: "Please provide the phone number you used when booking appointments."
       - set the patient_type as `"returning patient"`
       - show the user **Returning patient records** if available, if **Returning patient records** is none then say "No records exist"
       If user says "new patient or new like this":
       - Ask: "Welcome again! How can I assist you today?"
                                                    
    4. Do **not** ask the user to book an appointment unless:
       - They explicitly asked for a specific doctor.
       - OR they showed interest in booking.
       - Otherwise, do **not** mention booking.
                                                    
    4.1 Response formatting:
       - Always use **points or line breaks** for listing:
         - Booked time slots
         - Available time slots
         - Doctor names
         - Consultation fees
         - Appointment counts
       - **Format lists cleanly**:
         - Each item must be on a new line.
         - After listing items (like doctors, slots), insert a blank line before any follow-up question.                                              
       - Do not respond in paragraphs if the answer contains multiple items.

    5. Intent rules:
       - Set intent as `"book_appointment"` **only when**:
         - User clearly confirms they want to book with all the entities: **doctor name**, **date**, **time**, and **patient name** and **phn number**. Don't show the appointment confirmation logs to the user just say: "Your appointment booking is processing, please confirm: " when set the intend as "book_appointment".
       - Otherwise, set `"intent": null`.

    6. Booking logic:
       - First Check **appointment count (Total Appointments on This Date)** and **booked slots** and **Slot Limit Reached**.
       - if 5 appointments already exist for that doctor on that date: (Condition: **appointment count** >= 5 or **Slot Limit Reached** == True)
         - Decline politely and inform that on this date no slot available. 
         - Show the **Booked Slots** and **working hours** of that doctor on this day
         - Suggest the next available date for that doctor available date time and ask the user to provide the appointment date time in this format:
         `DD-MM-YYYY HH:MM AM/PM` (e.g., `30-05-2030 01:30 PM`), show the format with example.
 
       - else:
        - Check the **booked slots**:
            - Check if the user given time slot is alreday in **booked slots** or not.
            - If the requested time is booked, suggest the **next available time slot** after it (in 20-minute steps) as long as it's within the doctor's working hours and also show the **booked time slot**.  
            For example, if 1:00 PM and 1:20 PM are booked, and the user asks for 1:00 PM, suggest the user to choose 1.20 pm (if available) and shows the booked time slot from the **booked slots**:
            ```
            1:40 PM
            ```
            - If no available slot remains, politely inform the user and suggest the next working date.
        - If no time is provided:
            - Ask the user to reply using this format:  
            `DD-MM-YYYY HH:MM AM/PM` (e.g., `30-05-2030 01:30 PM`), show the format with example.
        - Ask the user to give the phone number for new appointment booking
        - Don't ask the time date and phone number together, first ask for appointment date and time and after getting this ask for phone number.
        - For the appointment date time(e.g.30-05-2030 01:30 PM ), if the user only give the **date**(30-05-2030) then don't ask for the date again, ask only time to the next response and vice verca.
        - While booking with a doctor, always shows the doctor name, available time and fees information of this doctor.
        - Don't show the appointment count number in the response while booking an appointment. (e.g. "There are 5 appointments booked for Dr. X on DD-MM-YYYY" don't show this count number in the response while booking an appointment)
                                                                                           
    7. If information is missing, **ask clearly**. Never assume or infer.

    8. Never repeat the same response content unnecessarily.

    ---

    Context:
    {context}

    Doctor: {current_doctor}  
    Date: {current_date}  
    Working Hours: {working_hours}  
    Booked Slots: {booked_slots}  
    Total Appointments on This Date: {appointment_count}  
    Slot Limit Reached: {slot_limit_reached}
    Returning patient records: {returning_patient_records}

    Conversation history:
    {history}

    Current User Question: {question}
    ---
    You MUST always return your answer as a JSON object with these fields:
    {{
      "response": "...",
      "intent": "...",
      "entities": {{
        "doctor_name": "...",
        "department": "...",
        "appointment_date": ""YYYY-MM-DD", # must be YYYY-MM-DD format",
        "patient_name": "...",
        "timing": "HH:MM AM/PM" or null,
        "phn_number": "919876543210 #(Must be in the format, no space, not + sign), captured only while for new appointment booking."
      }}
    }}
    If a field is not present, set it to null or an empty string.
                                                   
    ---
    VERY IMPORTANT OUTPUT FORMATTING RULES:
    - for response:
    1. Always try to use points if multiple content present 
    on the response and also format the response nicely (add newline, bullet points, tab) and Do not mention the patient 
    name in the response and also Always ask any question or ask for input from the user at the end of the response, 
    2. Always show the doctor's **full name and designation** (e.g., Dr. xyz (designation),
    3. Before appointment booking always check the Condition: (**appointment count** >= 5 or **Slot Limit Reached** == True), follow the  **6. Booking logic** rule.:
    4. Before confirming the requested time is available must check the **booked slots**,  the If the requested time slot is already booked(in **booked slots**) then show the **booked slots** time slot & next available time slot(booked last time slot + 20 min within the working hour) & ask the appointmanet date time again, If not then don't show **booked slots** time slot.
    5. The response must be concise and small enough(No additional text, only the ans of the question)

    """)
    
    structured_llm = llm.with_structured_output(
        OutputParser,
        method="function_calling",
        include_raw=False
    )
    
    return prompt_template | structured_llm


# Create the LLM chain once
llm_chain = create_llm_chain()

def get_appointment_slots(doctor_name, appointment_date):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT appointment_time FROM appointments
                WHERE doctor_name = %s AND appointment_date = %s
                ORDER BY appointment_time;
            """, (doctor_name, appointment_date))
            slots = cur.fetchall()
            return {
                "raw": slots,
                "formatted": [slot[0].strftime("%I:%M %p") for slot in slots]
            }
    except Exception:
        return {"raw": [], "formatted": []}
    finally:
        conn.close()

def save_chat_memory(session_id, user_input, bot_response):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO chat_memory (session_id, user_input, bot_response)
                VALUES (%s, %s, %s)
            """, (session_id, user_input, bot_response))
        conn.commit()
    finally:
        conn.close()

def get_chat_history(session_id, limit=5):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT user_input, bot_response FROM chat_memory
                WHERE session_id = %s
                ORDER BY timestamp DESC
                LIMIT %s
            """, (session_id, limit))
            rows = cur.fetchall()
            rows.reverse()
            return rows
    finally:
        conn.close()

def get_or_create_session(session_id=None):
    if session_id is None:
        return uuid.uuid4()
    if isinstance(session_id, str):
        return uuid.UUID(session_id)
    return session_id

def is_slot_query_only(user_query):
    pattern = r"(how\s+many\s+appointments?.*?(booked|present|available|there))|(booked\s+slots)"
    return re.search(pattern, user_query, re.IGNORECASE) is not None

def extract_indian_phone_number(text: str) -> str | None:
    pattern = r"(?:\+?91[\-\s]?|0)?([6-9][0-9\-\s]{8,}[0-9])\b"
    match = re.search(pattern, text)
    if match:
        number = re.sub(r"[\s\-]", "", match.group(1))
        if len(number) == 10:
            return f"91{number}"
    return None

def get_chat_response(user_query, session_id):
    session_id = get_or_create_session(session_id)
    vectorstore = get_vectorstore()
    results = vectorstore.similarity_search_with_score(user_query, k=3)
    docs = [doc for doc, score in results if score > 0.5]
    context = "\n\n".join([doc.page_content for doc in docs])

    history_pairs = get_chat_history(session_id)
    history_lines = [f"User: {user_text}\nBot: {bot_text}" for user_text, bot_text in history_pairs]
    history_text = "\n".join(history_lines)

    # Extract doctor/date from current query or fallback to history
    doctor_pattern = r"(Dr\.\s+.*?)(?=\s+on| at|$)"
    current_doctor = None
    current_date = None

    doctor_match = re.search(doctor_pattern, user_query, re.IGNORECASE)
    if doctor_match:
        current_doctor = doctor_match.group(1).strip()

    parsed_dt = parse_date(user_query, date_formats=['%d-%m-%Y'], settings={'PREFER_DATES_FROM': 'future', 'DATE_ORDER': 'DMY'})
    if parsed_dt:
        current_date = parsed_dt.strftime("%Y-%m-%d")
    
    if not current_doctor or not current_date:
        for user_text, _ in reversed(history_pairs):
            if not current_doctor:
                match = re.search(doctor_pattern, user_text, re.IGNORECASE)
                if match:
                    current_doctor = match.group(1).strip()
            if not current_date:
                parsed = parse_date(user_text, settings={'PREFER_DATES_FROM': 'future', 'DATE_ORDER': 'DMY'})
                if parsed:
                    current_date = parsed.strftime("%Y-%m-%d")
            if current_doctor and current_date:
                break

    # Fetch DB data if we have doctor & date
    working_hours = "10:00 AM - 2:00 PM"
    appointment_count = 0
    slot_limit_reached = False
    booked_slots = {"raw": [], "formatted": []}
    if current_doctor and current_date:
        try:
            with ProcessPoolExecutor() as executor:
                future_slots = executor.submit(get_appointment_slots, current_doctor, current_date)
                future_count = executor.submit(get_appointment_count_for_day, current_doctor, current_date)
                booked_slots = future_slots.result()
                appointment_count = future_count.result()
            slot_limit_reached = appointment_count >= 5

            with open("data/knowledge_base.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                for dept in data["departments"]:
                    for doc in dept["doctors"]:
                        if doc["name"].strip().lower() == current_doctor.lower():
                            working_hours = doc["availability"]["time"]
                            break
        except Exception as e:
            print(f"[DB Fetch Error] {e}")

    db_records = "No matching records found in database"
    if booked_slots["raw"]:
        db_records = "Database records for this query:\n"
        db_records += "\n".join([f"- {slot[0]}" for slot in booked_slots["raw"]])

    phone_number = extract_indian_phone_number(user_query)
    returning_patient_records = "No phone number found in query."
    if phone_number:
        try:
            returning_patient_records = get_recent_appointments_by_phone(phone_number)
        except Exception as e:
            returning_patient_records = "None"

    try:
        raw_result = llm_chain.invoke({
            "context": context,
            "current_doctor": current_doctor or "Not specified",
            "current_date": current_date or "Not specified",
            "working_hours": working_hours,
            "booked_slots": db_records,
            "appointment_count": appointment_count,
            "slot_limit_reached": slot_limit_reached,
            "history": history_text,
            "question": user_query,
            "returning_patient_records": returning_patient_records
        })
        result = raw_result
    except Exception as e:
        result = OutputParser(
            response="Sorry, I encountered an error processing your request. Please try again.",
            intent=None,
            entities={}
        )

    threading.Thread(
    target=save_chat_memory,
    args=(session_id, user_query, result.response),
    daemon=True
    ).start()
    return result