# index_builder.py

import json
import os
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document

def build_index(json_path, index_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "departments" not in data:
        raise ValueError("JSON should contain 'departments' key")

    documents = []

    for department in data["departments"]:
        dept_name = department.get("name", "Unknown Department")
        dept_description = department.get("description", "")
        doc_text = f"Department: {dept_name}\nDescription: {dept_description}\n\nDoctors:\n"

        for doctor in department.get("doctors", []):
            doc_name = doctor.get("name", "Unknown")
            doc_qualification = doctor.get("qualification", "")
            doc_specialty = doctor.get("specialty", "")
            availability = doctor.get("availability", {})
            days = availability.get("days", "Not available")
            time = availability.get("time", "Not available")
            fee = availability.get("fee", "Not available")

            doc_text += (
                f"\nName: {doc_name}\n"
                f"Qualification: {doc_qualification}\n"
                f"Specialty: {doc_specialty}\n"
                f"Availability: {days} at {time}\n"
                f"Consultation Fee: {fee}\n"
            )

        # Create one chunk per department
        documents.append(Document(
            page_content=doc_text.strip(),
            metadata={"department": dept_name}
        ))

    print(f"Total department-level documents to index: {len(documents)}")

    # Use OpenAI's small embedding model
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    embeddings = OpenAIEmbeddings(
        api_key=OPENAI_API_KEY,
        model="text-embedding-3-small"
    )
    db = FAISS.from_documents(documents, embeddings)
    db.save_local(index_path)

    print(f"Vector index saved at: {index_path}")

if __name__ == "__main__":
    build_index("data/knowledge_base.json", "vectorstore")