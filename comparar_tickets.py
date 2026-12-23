import csv
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
JIRA_DIR = BASE_DIR / "reportes_jira"
ODOO_DIR = BASE_DIR / "reportes csv - smi"
OUTPUT_DIR = BASE_DIR / "reportes_csv"
OUTPUT_FILE = OUTPUT_DIR / f"comparacion_tickets_{datetime.now():%Y-%m-%d}.csv"

def get_latest_file(directory, prefix):
    files = Path(directory).glob(f"{prefix}[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].csv")
    return max(files, key=lambda path: path.name, default=None)

def read_full_data(filepath):
    rows = {}
    if not filepath:
        return rows
    with filepath.open("r", encoding="utf-8-sig", newline="") as csvfile:
        for row in csv.DictReader(csvfile):
            ticket_id = row.get("ID_unico", "").strip() if "ID_unico" in row else row.get("Number ID", "").strip()
            if ticket_id.isdigit() and ticket_id not in rows:
                rows[ticket_id] = row
    return rows

def main():
    jira_file = get_latest_file(JIRA_DIR, "tickets_smi_jira_")
    odoo_file = get_latest_file(ODOO_DIR, "tickets_smi_")
    if not jira_file:
        print(f"No se encontró archivo Jira en '{JIRA_DIR}'")
        return 1
    if not odoo_file:
        print(f"No se encontró archivo Odoo en '{ODOO_DIR}'")
        return 1
    jira_data, odoo_data = read_full_data(jira_file), read_full_data(odoo_file)
    jira_ids, odoo_ids = set(jira_data), set(odoo_data)
    solo_jira, solo_odoo, ambos = jira_ids - odoo_ids, odoo_ids - jira_ids, jira_ids & odoo_ids
    print(f"Jira: {len(jira_ids)} | Odoo: {len(odoo_ids)} | En ambos: {len(ambos)}")

    if ambos:
        with odoo_file.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            fieldnames = list(reader.fieldnames or [])
            if "URL Jira" not in fieldnames:
                fieldnames.append("URL Jira")
            rows = list(reader)
        for row in rows:
            ticket_id = row.get("Number ID", "").strip()
            row["URL Jira"] = jira_data.get(ticket_id, {}).get("URL", "") if ticket_id in ambos else ""
        with odoo_file.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    OUTPUT_DIR.mkdir(exist_ok=True)
    fields = ["Situación", "ID", "Sistema Origen", "Título", "Estado Jira", "Estado Odoo", "URL"]
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields)
        writer.writeheader()
        for ticket_id in sorted(solo_jira, key=int):
            row = jira_data[ticket_id]
            writer.writerow({"Situación": "Solo en Jira", "ID": f"SIS-{ticket_id}", "Sistema Origen": "Jira", "Título": row.get("Resumen", ""), "Estado Jira": row.get("Estado", ""), "Estado Odoo": "", "URL": row.get("URL", "")})
        for ticket_id in sorted(solo_odoo, key=int):
            row = odoo_data[ticket_id]
            writer.writerow({"Situación": "Solo en Odoo", "ID": f"SIS-{ticket_id}", "Sistema Origen": "Odoo", "Título": row.get("Título", ""), "Estado Jira": "", "Estado Odoo": row.get("Estado", ""), "URL": ""})
        for ticket_id in sorted(ambos, key=int):
            jira_row, odoo_row = jira_data[ticket_id], odoo_data[ticket_id]
            writer.writerow({"Situación": "En ambos", "ID": f"SIS-{ticket_id}", "Sistema Origen": "Ambos", "Título": jira_row.get("Resumen", ""), "Estado Jira": jira_row.get("Estado", ""), "Estado Odoo": odoo_row.get("Estado", ""), "URL": jira_row.get("URL", "")})
    print(f"Reporte generado: {OUTPUT_FILE}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
