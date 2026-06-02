"""
e-bloc.ro PPC ENERGIE Invoice Fetcher
Logs in, fetches invoice list, and downloads the PPC ENERGIE PDF for a given month.
Supports multiple associations (my11, my5).

This script ONLY downloads. All parsing / splitting / mapping is done by the agent.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

import requests

SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent.parent.parent  # D:\asociatii
CREDENTIALS_FILE = SCRIPT_DIR.parent.parent / "credentials.json"

BASE_URL = "https://www.e-bloc.ro"
LOGIN_URL = f"{BASE_URL}/index.php?profil=0"
INVOICES_URL = f"{BASE_URL}/ajax/AjaxGetFacturiDoc.php"
INVOICE_DOWNLOAD_URL = f"{BASE_URL}/ajax/DownloadFacturiDoc.php"

COMMON_HEADERS = {
    "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8,nl;q=0.7,ro;q=0.6",
    "Connection": "keep-alive",
    "DNT": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "sec-ch-ua": '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

MONTH_NAMES_RO = {
    1: "Ianuarie", 2: "Februarie", 3: "Martie", 4: "Aprilie",
    5: "Mai", 6: "Iunie", 7: "Iulie", 8: "August",
    9: "Septembrie", 10: "Octombrie", 11: "Noiembrie", 12: "Decembrie",
}

DEFAULT_ASSOCIATION = "my11"

# Supplier match tokens for electricity invoices (case-insensitive).
ENERGY_TOKENS = ("PPC ENERGIE", "PPC ", "ENEL", "ENERGIE")


def load_config():
    with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["ebloc"]


def get_association(config, assoc_key):
    """Get association config by key (my11, my5, etc.)."""
    associations = config.get("associations", {})
    if assoc_key not in associations:
        available = ", ".join(associations.keys())
        raise ValueError(f"Unknown association '{assoc_key}'. Available: {available}")
    return associations[assoc_key]


def login(session, config):
    """Login to e-bloc.ro and return the PHPSESSID."""
    headers = {
        **COMMON_HEADERS,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Cache-Control": "max-age=0",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/index.php",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }

    data = urlencode({
        "pUser": config["username"],
        "pPass": config["password"],
    })

    resp = session.post(LOGIN_URL, headers=headers, data=data, allow_redirects=True)
    resp.raise_for_status()

    phpsessid = session.cookies.get("PHPSESSID")
    if not phpsessid:
        raise RuntimeError("Login failed: no PHPSESSID cookie received")

    if "pUser" in resp.text and "pPass" in resp.text and "autentificare" in resp.text.lower():
        raise RuntimeError("Login failed: still on login page")

    return phpsessid


def fetch_invoices(session, asociatie_id, month_str):
    """Fetch invoice list for a given month (YYYY-MM format)."""
    headers = {
        **COMMON_HEADERS,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/index.php?page=8",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "X-Requested-With": "XMLHttpRequest",
    }

    data = urlencode({
        "pIdAsoc": asociatie_id,
        "pLuna": month_str,
    })

    resp = session.post(INVOICES_URL, headers=headers, data=data)
    resp.raise_for_status()
    return resp.json()


def download_invoice_pdf(session, guid_doc, save_path):
    """Download a single invoice PDF by guid_doc."""
    headers = {
        **COMMON_HEADERS,
        "Accept": "application/pdf,*/*",
        "Referer": f"{BASE_URL}/index.php?page=8",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
    }

    url = f"{INVOICE_DOWNLOAD_URL}?guid_doc={guid_doc}"
    resp = session.get(url, headers=headers)
    resp.raise_for_status()

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, "wb") as f:
        f.write(resp.content)

    return len(resp.content)


def parse_invoices(invoices_data):
    """Parse the API response dict into a list of invoice records."""
    invoices = []
    if isinstance(invoices_data, dict):
        for key, inv in invoices_data.items():
            if not isinstance(inv, dict) or inv.get("status") != "ok":
                continue
            invoices.append(inv)
    elif isinstance(invoices_data, list):
        invoices = [inv for inv in invoices_data if isinstance(inv, dict)]
    return invoices


def is_energy_invoice(furnizor):
    """True if the supplier looks like an electricity provider (PPC ENERGIE)."""
    f = furnizor.upper()
    return "PPC ENERGIE" in f or ("PPC" in f and "ENERGIE" in f) or "ENEL" in f


def print_usage():
    print("Usage: ebloc_energie.py [ASSOCIATION] [YYYY-MM] [--all]", file=sys.stderr)
    print("", file=sys.stderr)
    print("  ASSOCIATION  my11 (default) or my5", file=sys.stderr)
    print("  YYYY-MM      Month to fetch (default: current month)", file=sys.stderr)
    print("  --all        Download ALL invoices (default: only PPC ENERGIE)", file=sys.stderr)
    print("", file=sys.stderr)
    print("Examples:", file=sys.stderr)
    print("  ebloc_energie.py my11 2026-01", file=sys.stderr)
    print("  ebloc_energie.py my5 2025-12", file=sys.stderr)
    print("  ebloc_energie.py my5", file=sys.stderr)


def main():
    # Parse arguments
    assoc_key = None
    month_str = None
    download_all = False

    # Load config early to know valid association keys
    config = load_config()
    valid_assocs = set(config.get("associations", {}).keys())

    for arg in sys.argv[1:]:
        if arg == "--all":
            download_all = True
        elif arg == "--help" or arg == "-h":
            print_usage()
            sys.exit(0)
        elif arg in valid_assocs:
            assoc_key = arg
        elif not month_str:
            month_str = arg

    if not assoc_key:
        assoc_key = DEFAULT_ASSOCIATION

    if not month_str:
        month_str = datetime.now().strftime("%Y-%m")

    try:
        dt = datetime.strptime(month_str, "%Y-%m")
    except ValueError:
        print(json.dumps({"error": f"Invalid month format: {month_str}. Use YYYY-MM."}))
        sys.exit(1)

    # Get association config
    assoc = get_association(config, assoc_key)
    asociatie_id = assoc["id"]
    output_base = assoc["output_dir"]  # e.g. "my11" or "my5"

    month_name_ro = MONTH_NAMES_RO[dt.month]
    output_dir = PROJECT_DIR / output_base / month_name_ro

    print(f"Association: {assoc['name']} ({assoc_key}, ID={asociatie_id})", file=sys.stderr)

    session = requests.Session()
    session.cookies.set("username", config["username"], domain="www.e-bloc.ro")
    session.cookies.set("avizier-luna-cur", "-", domain="www.e-bloc.ro")
    session.cookies.set("facturi-luna-cur", "-", domain="www.e-bloc.ro")
    session.cookies.set("index-luna-cur", "-", domain="www.e-bloc.ro")
    session.cookies.set("asoc-cur", asociatie_id, domain="www.e-bloc.ro")

    # Step 1: Login
    print(f"Logging in as {config['username']}...", file=sys.stderr)
    phpsessid = login(session, config)
    print(f"Login successful. PHPSESSID={phpsessid}", file=sys.stderr)

    # Step 2: Fetch invoices
    print(f"Fetching invoices for {assoc_key} {month_str}...", file=sys.stderr)
    invoices_data = fetch_invoices(session, asociatie_id, month_str)
    invoices = parse_invoices(invoices_data)
    print(f"Found {len(invoices)} invoices.", file=sys.stderr)

    # Build summary
    invoice_summary = []
    for inv in invoices:
        furnizor = inv.get("furnizor", "")
        numarul = inv.get("numarul", "")
        descriere = inv.get("descriere", "")
        suma_bani = int(inv.get("suma", 0))
        suma_lei = suma_bani / 100.0
        guid_doc = inv.get("guid_doc", "")

        invoice_summary.append({
            "furnizor": furnizor,
            "numar": numarul,
            "descriere": descriere,
            "suma_lei": suma_lei,
            "data_factura": inv.get("data_facturii", ""),
            "data_scadenta": inv.get("data_scadenta", ""),
            "guid_doc": guid_doc,
            "is_energy_invoice": is_energy_invoice(furnizor),
            "id_factura": inv.get("id_factura", ""),
        })

    # Step 3: Download PDFs (default: only PPC ENERGIE)
    downloaded = []
    if download_all:
        to_download = invoice_summary
    else:
        to_download = [inv for inv in invoice_summary if inv["is_energy_invoice"]]

    for inv in to_download:
        guid = inv["guid_doc"]
        if not guid:
            continue

        filename = f"BlocManagerNET_Doc_{guid}.pdf"
        save_path = output_dir / filename

        if save_path.exists():
            print(f"  Already exists: {save_path}", file=sys.stderr)
            downloaded.append({
                "file": str(save_path),
                "furnizor": inv["furnizor"],
                "numar": inv["numar"],
                "descriere": inv["descriere"],
                "status": "already_exists",
            })
            continue

        print(f"Downloading: {inv['furnizor']} ({inv['numar']}) -> {filename}", file=sys.stderr)
        try:
            size = download_invoice_pdf(session, guid, str(save_path))
            downloaded.append({
                "file": str(save_path),
                "furnizor": inv["furnizor"],
                "numar": inv["numar"],
                "descriere": inv["descriere"],
                "size_bytes": size,
                "status": "downloaded",
            })
        except Exception as e:
            print(f"  ERROR: {e}", file=sys.stderr)
            downloaded.append({
                "file": str(save_path),
                "furnizor": inv["furnizor"],
                "numar": inv["numar"],
                "descriere": inv["descriere"],
                "error": str(e),
                "status": "error",
            })

    # Output JSON result
    result = {
        "association": assoc_key,
        "association_name": assoc["name"],
        "month": month_str,
        "month_name_ro": month_name_ro,
        "session_id": phpsessid,
        "output_dir": str(output_dir),
        "invoices": invoice_summary,
        "downloaded_files": downloaded,
        "total_invoices": len(invoice_summary),
        "energy_invoices": len([i for i in invoice_summary if i["is_energy_invoice"]]),
    }

    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
