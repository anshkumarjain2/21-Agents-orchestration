import requests
import sys
import json

sys.stdout.reconfigure(encoding="utf-8")

print("=== 1. CHECKING HEALTH & ROOT ===")
r_health = requests.get("http://localhost:8000/health").json()
print("Health:", r_health)

r_root = requests.get("http://localhost:8000/")
print("Root Status:", r_root.status_code, "Content-Type:", r_root.headers.get("content-type"))
print("Root serves React HTML:", '<div id="root">' in r_root.text)

print("\n=== 2. TESTING CHATBOT (QA LEAD: Aisha Sharma) ===")
qa_payload = {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "target_agent_id": "qa_lead",
    "instruction": "Write a quick test plan for our enterprise CRM webhook."
}
r_qa = requests.post("http://localhost:8000/api/run-task", json=qa_payload).json()
print("QA Lead Status:", r_qa.get("status"))
print("Execution Mode:", r_qa.get("execution_mode"))
print("QA Lead Deliverable Sample:", str(r_qa.get("deliverable"))[:200].replace("\n", " "))

print("\n=== 3. TESTING CHATBOT (CEO: Alex Vance) ===")
ceo_payload = {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "target_agent_id": "ceo",
    "instruction": "What is our Q4 revenue target and automation priority?"
}
r_ceo = requests.post("http://localhost:8000/api/run-task", json=ceo_payload).json()
print("CEO Status:", r_ceo.get("status"))
print("CEO Deliverable Sample:", str(r_ceo.get("deliverable"))[:200].replace("\n", " "))

print("\n=== 4. TESTING CRM LEADS & INTEGRATIONS ===")
r_leads = requests.get("http://localhost:8000/api/crm/leads").json()
print("CRM Total Leads:", len(r_leads.get("leads", [])))

r_integ = requests.get("http://localhost:8000/api/crm/integrations").json()
print("Supabase Status:", r_integ.get("supabase", {}).get("status"))
print("Google Sheets Webhook Configured:", r_integ.get("google_sheets_crm", {}).get("webhook_configured"))

print("\n=== 5. CHECKING FRONTEND DEV SERVER ON 5173 ===")
try:
    r_dev = requests.get("http://localhost:5173/")
    print("Vite Dev Server (Port 5173) Status:", r_dev.status_code)
except Exception as e:
    print("Vite Dev Server not responding:", e)

print("\nALL VERIFICATION CHECKS COMPLETE!")
