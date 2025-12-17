import requests
from bs4 import BeautifulSoup

# Mapping: Hospital ID -> File hosted by Flask
HOSPITAL_MAP = {
    101: "h1.html",  # Apollo
    102: "h2.html",  # Fortis
    103: "h3.html"   # AIIMS
}

BASE_URL = "http://localhost:5000/static/fake_sites/"

class HospitalDirectorySource:
    def __init__(self):
        self.source_name = "HospitalDirectory"

    def fetch_evidence(self, hospital_id, doctor_name):
        filename = HOSPITAL_MAP.get(hospital_id)
        if not filename:
            return {"error": f"No scraping map for hospital {hospital_id}"}

        url = f"{BASE_URL}{filename}"
        
        try:
            # 1. Fetch the page
            resp = requests.get(url, timeout=5)
            if resp.status_code != 200:
                return {"error": f"Page load failed: {resp.status_code}"}

            soup = BeautifulSoup(resp.text, 'html.parser')
            evidence = {}

            # 2. Extract General Hospital Info
            addr = soup.select_one("p.address")
            phone = soup.select_one("p.phone")
            
            if addr: evidence["practice_address"] = addr.get_text(strip=True).replace("Address: ", "")
            if phone: evidence["practice_phone"] = phone.get_text(strip=True).replace("Contact: ", "")

            # 3. SMART MATCHING LOGIC (The Fix)
            doc_found = False
            
            # Step A: Clean the DB Name (Remove "(ER Lead)")
            # "Dr. A (ER Lead)" -> "Dr. A"
            clean_db_name = doctor_name.split('(')[0].strip().lower()

            for card in soup.select("div.doctor_card"):
                name_tag = card.select_one("p.doctor_name")
                if name_tag:
                    html_name = name_tag.get_text(strip=True).lower()
                    
                    # Step B: Check if "dr. a" is inside the HTML name
                    if clean_db_name in html_name:
                        doc_found = True
                        
                        # Extract License
                        lic = card.select_one("p.license_id")
                        if lic: evidence["license_id"] = lic.get_text(strip=True).replace("License: ", "")
                        
                        # Extract Specialty
                        spec = card.select_one("p.specialty")
                        if spec: evidence["specialty"] = spec.get_text(strip=True)
                        break
            
            if not doc_found:
                # This new error message will confirm the update worked
                return {"error": f"Doctor '{clean_db_name}' not found in {filename}"}

            # 4. Check for Timings
            body_text = soup.get_text()
            if "Timings:" in body_text:
                evidence["opd_timings"] = "24x7 (Emergency)"
            else:
                evidence["opd_timings"] = None

            return {"data": evidence, "url": url}

        except Exception as e:
            return {"error": str(e)}