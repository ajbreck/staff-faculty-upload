# Copilot Instructions for staff-faculty-upload

## Project Purpose
This project builds a Python program to:
- Read a CSV file containing staff and faculty data
- Prepare a JSON object for each row
- Request an authorization token from the Veracross API
- Post each JSON object to the Veracross "create staff faculty" endpoint

## Key Integration Points
- **Veracross API Docs:** https://api-docs.veracross.com/
- **Create Staff/Faculty Endpoint:** https://api-docs.veracross.com/docs/docs/f13fc81a98cb9-create-staff-faculty

## Guidance for AI Coding Agents
- **File Organization:**
  - Main logic should start in `main.py`.
  - As complexity grows, consider splitting into modules (e.g., `veracross_api.py`, `csv_utils.py`).
- **CSV Handling:**
  - Use Python's built-in `csv` module or `pandas` for reading CSV files.
  - Validate and sanitize input data before preparing JSON payloads.
- **API Communication:**
  - Use `requests` library for HTTP calls.
  - Implement token retrieval as described in Veracross API docs.
  - Handle errors and log failed uploads for review.
- **Configuration:**
  - Store API credentials and endpoints in environment variables or a config file (avoid hardcoding sensitive info).
- **Workflow Example:**
  1. Read CSV file
  2. For each row, build JSON payload
  3. Request API token
  4. POST payload to Veracross endpoint
  5. Log results (success/failure)
- **Testing:**
  - Add sample CSV files and mock API responses for local testing.
- **Documentation:**
  - Update `README.md` with usage instructions and environment setup as the project evolves.

## Example: Minimal Main Script
```python
# main.py
import csv
import requests

def read_csv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

def get_token():
    # Implement token request per Veracross docs
    pass

def post_staff_faculty(data, token):
    # Implement POST to Veracross endpoint
    pass


## Example: Minimal Main Script
```python
# main.py
import csv
import requests

def read_csv(path):
  with open(path, newline='') as f:
    return list(csv.DictReader(f))

def get_token():
  # Implement token request per Veracross docs
  pass

def post_staff_faculty(data, token, school_route):
  url = f"https://api.veracross.com/{school_route}/v3/staff_faculty"
  payload = {"data": data}
  headers = {
    "X-API-Revision": "",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Authorization": token
  }
  response = requests.post(url, json=payload, headers=headers)
  return response.json()

if __name__ == "__main__":
  rows = read_csv("staff_faculty.csv")
  token = get_token()
  school_route = "YOUR_SCHOOL_ROUTE"  # Replace with actual value
  for row in rows:
    # Map CSV row to API fields as needed
    result = post_staff_faculty(row, token, school_route)
    print(result)
```

### Example Veracross API Call
```python
import requests

url = "https://api.veracross.com/{school_route}/v3/staff_faculty"

payload = { "data": {
  "name_prefix": 0,
  "name_suffix": 0,
  "first_name": "string",
  "middle_name": "string",
  "last_name": "string",
  "maiden_name": "string",
  "preferred_name": "string",
  "household_id": 0,
  "gender": 0,
  "pronouns": 0,
  "birth_date": "string",
  "date_hired": "string",
  "date_terminated": "string",
  "employee_roles": "string",
  "full_time_percentage": 0,
  "job_title": "string",
  "employee_code": 0,
  "campus": 0,
  "primary_department": 0,
  "additional_departments": "string",
  "faculty_type": 0,
  "email_1": "string",
  "email_2": "string",
  "home_phone": "string",
  "mobile_phone": "string",
  "business_phone": "string",
  "license_plate": "string",
  "address_1": "string",
  "address_2": "string",
  "address_3": "string",
  "city": "string",
  "state": "string",
  "postal_code": "string",
  "country": 0,
  "legacy_id": "string"
} }
headers = {
  "X-API-Revision": "",
  "Content-Type": "application/json",
  "Accept": "application/json",
  "Authorization": "YOUR_API_TOKEN"
}

response = requests.post(url, json=payload, headers=headers)
print(response.json())
```
if __name__ == "__main__":
    rows = read_csv("staff_faculty.csv")
    token = get_token()
    for row in rows:
        payload = {/* build JSON from row */}
        post_staff_faculty(payload, token)
```

---

*Update this file as the project evolves to help AI agents stay productive and aligned with project-specific practices.*
