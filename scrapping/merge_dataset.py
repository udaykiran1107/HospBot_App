import json

# Load your scraped data
with open("hospital_data.json") as f:
    departments_data = json.load(f)

with open("doctors.json") as f:
    availability_data = json.load(f)

# Step 1: Create a dictionary for quick availability lookup
availability_map = {doc["name"]: doc for doc in availability_data}

# Step 2: Merge into structured KB
knowledge_base = {"departments": []}

for dept in departments_data["departments"]:
    department_entry = {
        "name": dept["department_name"],
        "description": dept["description"],
        "doctors": []
    }
    
    for doctor in dept["doctors"]:
        # Find matching availability
        doc_availability = availability_map.get(doctor["name"], {})
        
        merged_doctor = {
            **doctor,  # Name, qualification, specialty
            "availability": {
                "days": doc_availability.get("days", "N/A"),
                "time": doc_availability.get("time", "N/A"),
                "fee": doc_availability.get("fee", "N/A")
            },
            "slots_booked": {}  # Initialize empty slots
        }
        department_entry["doctors"].append(merged_doctor)
    
    knowledge_base["departments"].append(department_entry)

# Save the structured KB
with open("knowledge_base.json", "w") as f:
    json.dump(knowledge_base, f, indent=2)