import csv
import os
import re
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
JIRA_URL = os.getenv("JIRA_BASE_URL", "").rstrip("/")
EMAIL = os.getenv("JIRA_USER_EMAIL", "")
TOKEN = os.getenv("JIRA_API_TOKEN", "")
OUTPUT_DIR = BASE_DIR / "reportes_jira"
OUTPUT_DIR.mkdir(exist_ok=True)
ARCHIVO_CSV = OUTPUT_DIR / f"tickets_smi_jira_{datetime.now():%Y-%m-%d}.csv"

def get_jira_session():
    if not all((JIRA_URL, EMAIL, TOKEN)):
        return None
    session = requests.Session()
    session.auth = HTTPBasicAuth(EMAIL, TOKEN)
    session.headers.update({"Accept": "application/json"})
    return session

def test_connectivity(session):
    try:
        response = session.get(f"{JIRA_URL}/rest/api/3/myself", timeout=15)
        response.raise_for_status()
        user = response.json()
        print(f"Conexión exitosa. Usuario: {user.get('displayName')}")
        return user.get("accountId")
    except requests.RequestException as exc:
        print(f"No se pudo conectar con Jira: {exc}")
        return None

def fetch_assigned_tickets(session, account_id):
    if not session or not account_id:
        return []
    endpoint = f"{JIRA_URL}/rest/api/3/search/jql"
    query = {"jql": f'assignee = "{account_id}" AND (created >= "-20d" OR updated >= "-20d") ORDER BY updated DESC', "maxResults": 100, "fields": "issuetype,summary,reporter,status,created,updated"}
    issues = []
    try:
        while True:
            response = session.get(endpoint, params=query, timeout=15)
            response.raise_for_status()
            page = response.json()
            issues.extend(page.get("issues", []))
            token = page.get("nextPageToken")
            if not token:
                return issues
            query["nextPageToken"] = token
    except requests.RequestException as exc:
        print(f"No se pudieron obtener los tickets: {exc}")
        return None

def format_jira_date(date_str):
    if not date_str:
        return "N/A"
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except ValueError:
        return date_str

def main():
    session = get_jira_session()
    if not session:
        print("Error: faltan JIRA_BASE_URL, JIRA_USER_EMAIL o JIRA_API_TOKEN en .env")
        return 1
    account_id = test_connectivity(session)
    if not account_id:
        return 1
    issues = fetch_assigned_tickets(session, account_id)
    if issues is None:
        return 1
    fields = ["ID_unico", "Tipo", "ID", "Resumen", "Informador", "Estado", "Fecha Creación", "Última Actualización", "URL"]
    with ARCHIVO_CSV.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields)
        writer.writeheader()
        for issue in issues:
            data = issue.get("fields", {})
            ticket_id = issue.get("key", "")
            match = re.search(r"\d+", ticket_id)
            reporter = data.get("reporter") or {}
            writer.writerow({"ID_unico": match.group() if match else ticket_id, "Tipo": (data.get("issuetype") or {}).get("name", "N/A"), "ID": ticket_id, "Resumen": data.get("summary", ""), "Informador": reporter.get("displayName", "Sin informador"), "Estado": (data.get("status") or {}).get("name", "N/A"), "Fecha Creación": format_jira_date(data.get("created")), "Última Actualización": format_jira_date(data.get("updated")), "URL": f"{JIRA_URL}/browse/{ticket_id}"})
    print(f"Proceso completado: {len(issues)} tickets en {ARCHIVO_CSV}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
