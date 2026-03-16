
import requests
from bs4 import BeautifulSoup
import json

def scrape_hospital_department(url):
    """Dynamically scrapes department data from a hospital webpage"""
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Extract department name from page title or breadcrumbs
    dept_name = soup.find('h1').text.strip() if soup.find('h1') else url.split('/')[-1].replace('.php', '').title()
    
    # Extract description
    description = ""
    desc_container = soup.find('section', class_='callto-action-area')
    if desc_container:
        description = ' '.join(p.text.strip() for p in desc_container.find_all('p'))
    
    # Extract services
    services = []
    services_section = soup.find('ul', class_='liststyle') or soup.find('ul')
    if services_section:
        services = [li.text.strip() for li in services_section.find_all('li')]
    
    # Extract doctors
    doctors = []
    for doctor in soup.select('div.doctor'):
        doctors.append({
            "name": doctor.find('h2').text.strip() if doctor.find('h2') else "Unknown",
            "qualification": doctor.find('h3').text.strip() if doctor.find('h3') else "",
            "specialty": doctor.find('h4').text.strip() if doctor.find('h4') else ""
        })
    
    return {
        "department_name": dept_name,
        "description": description,
        "services": services,
        "doctors": doctors
    }

def save_to_json(data, filename='hospital_data.json'):
    """Saves data to JSON, appending if file exists"""
    try:
        with open(filename, 'r') as f:
            existing = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        existing = {"departments": []}
    
    # Check if department already exists
    if not any(dept['department_name'] == data['department_name'] for dept in existing["departments"]):
        existing["departments"].append(data)
    
    with open(filename, 'w') as f:
        json.dump(existing, f, indent=4)

if __name__ == "__main__":
    departments = [
        "https://asarfihospital.com/orthopedics.php",
        "https://asarfihospital.com/cardiology.php",
        "https://asarfihospital.com/neurology.php",
        "https://asarfihospital.com/urology.php"
    ]
    
    for url in departments:
        print(f"Scraping {url}...")
        try:
            data = scrape_hospital_department(url)
            save_to_json(data)
            print(f"→ Added {data['department_name']} with {len(data['doctors'])} doctors")  # Fixed parenthesis here
        except Exception as e:
            print(f"! Failed to scrape {url}: {str(e)}")
    
    print("Scraping completed. Data saved to hospital_data.json")