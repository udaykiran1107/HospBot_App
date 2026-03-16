from modules.chatbot_agent import get_chat_response
from modules.appointment_manager import book_appointment
import uuid
from datetime import datetime
from dateutil.parser import parse as parse_datetime
from modules.db_utils import get_db_connection
import json

session_id = str(uuid.uuid4())
pending_booking = {
    "doctor_name": None,
    "department": None,
    "appointment_date": None,
    "patient_name": None,
    "timing": None
}

awaiting_user_confirmation = False

while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ["exit", "quit"]:
        print("👋 Exiting. Have a great day!")
        break

    # Send input to chatbot
    result = get_chat_response(user_input, session_id)  
    response = result.response
    intent = result.intent
    entities = result.entities

    

    print(f"🤖 Bot: {response}")

    # If bot is still collecting information, just update context
    for key in pending_booking:
        if key in entities and entities[key]:
            try:
                if key == "appointment_date":
                    pending_booking[key] = parse_datetime(entities[key], fuzzy=True).date()
                elif key == "timing":
                    pending_booking[key] = parse_datetime(entities[key], fuzzy=True).time()
                else:
                    pending_booking[key] = entities[key]
            except:
                continue

    # Check if the bot is now asking the user for confirmation
    if intent == "book_appointment" and all(pending_booking.values()):
        # Ask the user to confirm the proposed time
        print("🤖 Bot: Please confirm if you'd like to book this appointment (yes/no).")
        awaiting_user_confirmation = True
        continue

    if awaiting_user_confirmation:
        if user_input.lower() in ["yes", "confirm", "sure", "okay"]:
            try:
                success, message = book_appointment(
                    session_id=session_id,
                    doctor_name=pending_booking["doctor_name"],
                    department=pending_booking["department"],
                    appointment_date=pending_booking["appointment_date"],
                    appointment_time=pending_booking["timing"],
                    patient_name=pending_booking["patient_name"]
                )

                if success:
                    print(f"🤖 Bot: {message}")
                    pending_booking = {k: None for k in pending_booking}
                else:
                    print(f"❌ Bot: {message}")
            except Exception as e:
                print(f"❌ Error during booking: {e}")
            finally:
                awaiting_user_confirmation = False
        else:
            print("🤖 Bot: Got it. I won’t book the appointment until you confirm.")
            awaiting_user_confirmation = False

