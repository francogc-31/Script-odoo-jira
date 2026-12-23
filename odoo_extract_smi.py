import csv
import os
import re
import xmlrpc.client
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
URL = os.getenv("ODOO_URL", "").rstrip("/")
DB = os.getenv("ODOO_DB", "")
USER = os.getenv("ODOO_USER", "")
APIKEY = os.getenv("APIKEY", "")
OUTPUT_DIR = BASE_DIR / "reportes csv - smi"
OUTPUT_DIR.mkdir(exist_ok=True)
ARCHIVO_CSV = OUTPUT_DIR / f"tickets_smi_{datetime.now():%Y-%m-%d}.csv"
CSV_FILE_WEEKLY = OUTPUT_DIR / "tickets_smi_consolidado.csv"
CSV_FIELDS = ["Number ID", "Título", "Técnico", "Estado", "Cliente", "Fecha de creación", "Fecha de última modificación"]

def format_date(date_str):
    if not date_str:
        return ""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return date_str

def get_ticket_row(ticket):
    name = ticket.get("name", "")
    match = re.search(r"\d{4}", name)
    tech = ticket.get("user_id")
    status = ticket.get("stage_id")
    partner = ticket.get("partner_id")
    return {"Number ID": match.group() if match else "", "Título": name,
            "Técnico": tech[1] if isinstance(tech, list) and len(tech) > 1 else "Sin asignar",
            "Estado": status[1] if isinstance(status, list) and len(status) > 1 else "Sin estado",
            "Cliente": partner[1] if isinstance(partner, list) and len(partner) > 1 else "Sin cliente",
            "Fecha de creación": format_date(ticket.get("create_date")),
            "Fecha de última modificación": format_date(ticket.get("write_date"))}

def write_daily(tickets):
    with ARCHIVO_CSV.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(get_ticket_row(ticket) for ticket in tickets)

def update_consolidated(tickets):
    rows, titles = [], {}
    if CSV_FILE_WEEKLY.exists() and CSV_FILE_WEEKLY.stat().st_size > 0:
        with CSV_FILE_WEEKLY.open("r", newline="", encoding="utf-8-sig") as csvfile:
            for row in csv.DictReader(csvfile):
                row = {field: row.get(field, "") for field in CSV_FIELDS}
                titles[row["Título"]] = len(rows)
                rows.append(row)
    for ticket in tickets:
        new_row = get_ticket_row(ticket)
        title = new_row["Título"]
        if title in titles:
            rows[titles[title]]["Fecha de última modificación"] = new_row["Fecha de última modificación"]
        else:
            titles[title] = len(rows)
            rows.append(new_row)
    with CSV_FILE_WEEKLY.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

def main():
    if not all((URL, DB, USER, APIKEY)):
        print("Error: faltan ODOO_URL, ODOO_DB, ODOO_USER o APIKEY en .env")
        return 1
    try:
        common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
        uid = common.authenticate(DB, USER, APIKEY, {})
        if not uid:
            print("Error de autenticación: verifique las credenciales de Odoo")
            return 1
        models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")
        threshold = (datetime.now() - timedelta(days=20)).strftime("%Y-%m-%d %H:%M:%S")
        domain = [("partner_id", "child_of", 6683), "|", ("create_date", ">=", threshold), ("write_date", ">=", threshold)]
        fields = ["id", "name", "user_id", "write_date", "create_date", "stage_id", "partner_id"]
        tickets = models.execute_kw(DB, uid, APIKEY, "helpdesk.ticket", "search_read", [domain], {"fields": fields, "order": "write_date desc"})
        write_daily(tickets)
        update_consolidated(tickets)
        print(f"Se encontraron {len(tickets)} tickets. Archivos generados en {OUTPUT_DIR}")
        return 0
    except Exception as exc:
        print(f"Ocurrió un error general: {exc}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
