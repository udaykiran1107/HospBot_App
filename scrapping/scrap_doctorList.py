import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse, parse_qs
import json

def scrape_doctors_from_url(url):
    try:
        response = requests.get(url)
        soup = BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Error accessing {url}: {e}")
        return []

    doctors = []
    seen = set()
    parsed_url = urlparse(url)
    dept_name = parse_qs(parsed_url.query).get('dept_name', [''])[0]

    sections = soup.find_all(['div', 'section'])

    for section in sections:
        doctor = {'department': dept_name}
        text = section.get_text(separator="\n").strip()

        # Extract name
        name_match = re.search(r'Dr\.?\s+[A-Za-z .]+', text)
        if name_match:
            doctor['name'] = name_match.group().strip()
        else:
            continue  # Skip if no valid doctor name

        # Everything after the name
        name_end_index = text.find(doctor['name']) + len(doctor['name'])
        after_name_text = text[name_end_index:].strip()

        # Qualification
        qual_match = re.search(r'^(.*?)Available', after_name_text, re.DOTALL)
        if qual_match:
            doctor['qualification'] = qual_match.group(1).strip()

        # Days
        day_match = re.search(
            r'\b((?:MON|TUE|WED|THU|FRI|SAT|SUN)(?:\s*(?:-|TO|,)?\s*(?:MON|TUE|WED|THU|FRI|SAT|SUN))*)\b',
            text, re.IGNORECASE)
        if day_match:
            doctor['days'] = day_match.group().replace(" TO ", "-").replace(" ,", ",").strip().upper()

        # Time
        time_match = re.search(r'\d{1,2}:\d{2}[AP]M\s*-\s*\d{1,2}:\d{2}[AP]M', text)
        if time_match:
            doctor['time'] = time_match.group().replace(" ", "")

        # Fee
        fee_match = re.search(r'₹\s*\d+', text)
        if fee_match:
            doctor['fee'] = fee_match.group().replace(" ", "")

        # Save only if all fields are present
        if all(k in doctor for k in ['name', 'qualification', 'days', 'time', 'fee']):
            # Create a unique key for deduplication
            unique_key = (doctor['name'], doctor['qualification'], doctor['days'], doctor['time'], doctor['fee'])
            if unique_key not in seen:
                seen.add(unique_key)
                doctors.append(doctor)

    return doctors

# List of URLs
urls = [
    "https://asarfihospital.com/specialtie-doctors.php?dept_name=Cardiology&dept_code=CAR",
    "https://asarfihospital.com/specialtie-doctors.php?dept_name=Urology&dept_code=URO",
    "https://asarfihospital.com/specialtie-doctors.php?dept_name=Neurosurgery&dept_code=",
    "https://asarfihospital.com/specialtie-doctors.php?dept_name=Orthopaedics&dept_code=ORTH",
]

# Run and collect
all_doctors = []
for url in urls:
    doctors = scrape_doctors_from_url(url)
    print(f"\n✅ Scraped {len(doctors)} doctors from: {url}")
    for i, doc in enumerate(doctors, 1):
        print(f"  - {i}. {doc['name']} | {doc['qualification']} | {doc['days']} | {doc['time']} | {doc['fee']}")
    all_doctors.extend(doctors)

# Save to JSON
with open("doctors.json", "w") as f:
    json.dump(all_doctors, f, indent=2)
print("\n✅ All unique data saved to doctors.json")
