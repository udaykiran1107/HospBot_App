from flask import Flask, request, jsonify, render_template
from modules.chatbot_agent import get_chat_response
from modules.appointment_manager import book_appointment
from modules.db_utils import initialize_database
import uuid
from datetime import datetime, time
from dateutil.parser import parse as parse_datetime
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder="static", template_folder="templates")

# Initialize database tables
try:
    initialize_database()
    print("Database initialized successfully")
except Exception as e:
    print(f"Database initialization failed: {e}")

# Shared state
session_id = str(uuid.uuid4())
pending_booking = {
    "doctor_name": None,
    "department": None,
    "appointment_date": None,
    "patient_name": None,
    "timing": None,
    "phn_number": None
}
awaiting_user_confirmation = False

@app.route('/')
def home():
    global session_id, pending_booking, awaiting_user_confirmation

    # Reset state on homepage load
    session_id = str(uuid.uuid4())
    pending_booking = {
        "doctor_name": None,
        "department": None,
        "appointment_date": None,
        "patient_name": None,
        "timing": None,
        "phn_number": None
    }
    awaiting_user_confirmation = False

    return render_template("index.html")

@app.route('/chat', methods=['POST'])
def chat():
    global awaiting_user_confirmation, pending_booking

    user_input = request.json.get("message", "").strip()
    if not user_input:
        return jsonify({"response": "Please provide a message.", "error": True})

    print(f"[DEBUG] User input: '{user_input}'")
    print(f"[DEBUG] awaiting_user_confirmation: {awaiting_user_confirmation}")

    try:
        # Handle confirmation FIRST before calling chatbot
        if awaiting_user_confirmation:
            if user_input.lower() in ["yes", "confirm", "sure", "okay", "y", "hmm", "ok", "oky"]:
                try:
                    print(f"[DEBUG] Attempting to book appointment with:")
                    print(f"  Doctor: {pending_booking['doctor_name']}")
                    print(f"  Department: {pending_booking['department']}")
                    print(f"  Date: {pending_booking['appointment_date']}")
                    print(f"  Time: {pending_booking['timing']}")
                    print(f"  Patient: {pending_booking['patient_name']}")
                    print(f"  Phone: {pending_booking['phn_number']}")
                    
                    success, message = book_appointment(
                        session_id=session_id,
                        doctor_name=pending_booking["doctor_name"],
                        department=pending_booking["department"],
                        appointment_date=pending_booking["appointment_date"],
                        appointment_time=pending_booking["timing"],
                        patient_name=pending_booking["patient_name"],
                        phn_number=pending_booking["phn_number"]
                    )
                    
                    print(f"[DEBUG] Booking result: success={success}, message={message}")
                    
                    if success:
                        response = message
                        # Reset pending booking
                        pending_booking = {k: None for k in pending_booking}
                    else:
                        response = f"❌ {message}"
                except Exception as e:
                    print(f"[ERROR] Exception during booking: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    response = f"❌ Error during booking: {str(e)}"
                finally:
                    awaiting_user_confirmation = False
                
                return jsonify({
                    "response": response,
                    "intent": None,
                    "entities": {}
                })
            else:
                awaiting_user_confirmation = False
                response = "Got it. I won't book the appointment until you confirm."
                return jsonify({
                    "response": response,
                    "intent": None,
                    "entities": {}
                })

        # Get response from chatbot
        result = get_chat_response(user_input, session_id)
        response = result.response
        intent = result.intent if hasattr(result, 'intent') else None
        entities = result.entities if hasattr(result, 'entities') else {}

        # Update booking fields if present
        for key in pending_booking:
            if key in entities and entities[key]:
                try:
                    if key == "appointment_date":
                        pending_booking[key] = parse_datetime(entities[key]).date()
                    elif key == "timing":
                        try:
                            # Try parsing with AM/PM
                            pending_booking[key] = datetime.strptime(entities[key], "%I:%M %p").time()
                        except ValueError:
                            try:
                                # Fallback to 24-hour format
                                pending_booking[key] = datetime.strptime(entities[key], "%H:%M").time()
                            except:
                                continue
                    else:
                        pending_booking[key] = entities[key]
                except Exception as e:
                    print(f"Error processing {key}: {e}")
                    continue

        print(f"[DEBUG] Intent: {intent}")
        print(f"[DEBUG] Entities: {entities}")
        print(f"[DEBUG] Pending booking after update: {pending_booking}")
        print(f"[DEBUG] All fields filled: {all(pending_booking.values())}")

        # Ask for confirmation if ready
        if intent == "book_appointment" and all(pending_booking.values()):
            awaiting_user_confirmation = True
            print(f"[DEBUG] Setting awaiting_user_confirmation=True")
            print(f"[DEBUG] Pending booking: {pending_booking}")
            response = f"{response}\n\nType 'yes' to confirm or anything else to cancel."

        return jsonify({
            "response": response,
            "intent": intent,
            "entities": entities
        })

    except Exception as e:
        return jsonify({
            "response": f"Sorry, I encountered an error: {str(e)}",
            "error": True
        })

if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5001))
    app.run(host="0.0.0.0", port=port, debug=True)