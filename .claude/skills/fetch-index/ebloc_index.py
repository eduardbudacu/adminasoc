"""
e-bloc.ro Meter Index Fetcher
Logs in, fetches the meter index list (index contoare) for a given month,
computes per-apartment consumption and totals per staircase (scara).
Supports multiple associations (my11, my5).

Meter types:
  tip "1" = AR  (apa rece / cold water)
  tip "2" = ACM (apa calda menajera / hot water)

Indexes are stored in LITERS; consumption in mc = (index_nou - index_vechi) / 1000.

Apartments are returned in apartment order (ascending id_ap). The Nth apartment
(by ascending id_ap) is "Ap. N". Staircase membership is taken from the per-
association `scari` ranges configured in credentials.json (apartment numbers).
"""

import json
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
INDEX_URL = f"{BASE_URL}/ajax/AjaxGetIndexContoare.php"

# Liters per cubic meter (indexes are stored in liters)
LITERS_PER_MC = 1000.0

COMMON_HEADERS = {
    "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8,nl;q=0.7,ro;q=0.6",
    "Connection": "keep-alive",
    "DNT": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "sec-ch-ua": '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

# Meter type code -> short name
METER_TYPES = {"1": "AR", "2": "ACM"}

DEFAULT_ASSOCIATION = "my11"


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


def fetch_index(session, asociatie_id, month_str):
    """Fetch the meter index list for a given month (YYYY-MM format)."""
    headers = {
        **COMMON_HEADERS,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/index.php?page=10",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "X-Requested-With": "XMLHttpRequest",
    }

    data = urlencode({
        "pIdAsoc": asociatie_id,
        "pLuna": month_str,
        "pIdAp": "-1",
    })

    resp = session.post(INDEX_URL, headers=headers, data=data)
    resp.raise_for_status()
    return resp.json()


def to_int(value):
    """Parse an index value to int; return None for empty/non-numeric."""
    try:
        s = str(value).strip()
        return int(s) if s != "" else None
    except (TypeError, ValueError):
        return None


def parse_records(index_data):
    """Flatten the API response dict into a list of meter records (real meters only)."""
    records = []
    items = index_data.values() if isinstance(index_data, dict) else index_data
    for rec in items:
        if not isinstance(rec, dict) or rec.get("status") != "ok":
            continue
        tip = rec.get("tip", "0")
        # Skip the blank header row (id_ap=0, tip=0) and any non-water meters
        if tip not in METER_TYPES:
            continue
        if int(rec.get("id_ap", 0)) <= 0:
            continue
        records.append(rec)
    return records


def build_apartments(records):
    """Group meter records by apartment and compute consumption.

    Returns a list of apartment dicts sorted by id_ap ascending, with sequential
    apartment numbers (1..N) assigned by that order.
    """
    by_ap = {}
    for rec in records:
        id_ap = int(rec["id_ap"])
        tip = rec["tip"]
        index_vechi = to_int(rec.get("index_vechi"))
        index_nou = to_int(rec.get("index_nou"))
        citit = index_vechi is not None and index_nou is not None
        consum_mc = round((index_nou - index_vechi) / LITERS_PER_MC, 3) if citit else None

        ap = by_ap.setdefault(id_ap, {"id_ap": id_ap, "data": rec.get("data", "")})
        meter_name = METER_TYPES[tip]  # "AR" or "ACM"
        ap[meter_name] = {
            "index_vechi": index_vechi,
            "index_nou": index_nou,
            "consum_mc": consum_mc,
            "citit": citit,
        }

    apartments = [by_ap[k] for k in sorted(by_ap.keys())]
    for i, ap in enumerate(apartments, start=1):
        ap["ap_nr"] = i
    return apartments


def scara_for_apartment(ap_nr, scari):
    """Return the staircase name for a given apartment number, or None."""
    for s in scari:
        if s["ap_from"] <= ap_nr <= s["ap_to"]:
            return s["name"]
    return None


def compute_totals(apartments, scari):
    """Compute per-staircase and association totals for AR and ACM (mc)."""
    # Default: one implicit staircase covering everything
    if not scari:
        last = apartments[-1]["ap_nr"] if apartments else 0
        scari = [{"name": "Toata asociatia", "ap_from": 1, "ap_to": last}]

    scara_totals = {
        s["name"]: {"scara": s["name"], "ap_from": s["ap_from"], "ap_to": s["ap_to"],
                    "n_apartamente": 0, "total_AR_mc": 0.0, "total_ACM_mc": 0.0,
                    "necitite": 0}
        for s in scari
    }

    for ap in apartments:
        scara = scara_for_apartment(ap["ap_nr"], scari)
        ap["scara"] = scara
        if scara is None:
            continue
        st = scara_totals[scara]
        st["n_apartamente"] += 1
        ar, acm = ap.get("AR"), ap.get("ACM")
        if ar and ar["consum_mc"] is not None:
            st["total_AR_mc"] += ar["consum_mc"]
        if acm and acm["consum_mc"] is not None:
            st["total_ACM_mc"] += acm["consum_mc"]
        if (ar and not ar["citit"]) or (acm and not acm["citit"]):
            st["necitite"] += 1

    for st in scara_totals.values():
        st["total_AR_mc"] = round(st["total_AR_mc"], 2)
        st["total_ACM_mc"] = round(st["total_ACM_mc"], 2)

    totals_list = [scara_totals[s["name"]] for s in scari]
    grand = {
        "total_AR_mc": round(sum(st["total_AR_mc"] for st in totals_list), 2),
        "total_ACM_mc": round(sum(st["total_ACM_mc"] for st in totals_list), 2),
        "n_apartamente": sum(st["n_apartamente"] for st in totals_list),
        "necitite": sum(st["necitite"] for st in totals_list),
    }
    return totals_list, grand


def print_usage():
    print("Usage: ebloc_index.py [ASSOCIATION] [YYYY-MM]", file=sys.stderr)
    print("", file=sys.stderr)
    print("  ASSOCIATION  my11 (default) or my5", file=sys.stderr)
    print("  YYYY-MM      Month to fetch (default: current month)", file=sys.stderr)
    print("", file=sys.stderr)
    print("Examples:", file=sys.stderr)
    print("  ebloc_index.py my11 2026-04", file=sys.stderr)
    print("  ebloc_index.py my5 2026-04", file=sys.stderr)
    print("  ebloc_index.py my5", file=sys.stderr)


def main():
    assoc_key = None
    month_str = None

    config = load_config()
    valid_assocs = set(config.get("associations", {}).keys())

    for arg in sys.argv[1:]:
        if arg in ("--help", "-h"):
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
        datetime.strptime(month_str, "%Y-%m")
    except ValueError:
        print(json.dumps({"error": f"Invalid month format: {month_str}. Use YYYY-MM."}))
        sys.exit(1)

    assoc = get_association(config, assoc_key)
    asociatie_id = assoc["id"]
    scari = assoc.get("scari", [])

    print(f"Association: {assoc['name']} ({assoc_key}, ID={asociatie_id})", file=sys.stderr)

    session = requests.Session()
    session.cookies.set("username", config["username"], domain="www.e-bloc.ro")
    session.cookies.set("avizier-luna-cur", "-", domain="www.e-bloc.ro")
    session.cookies.set("facturi-luna-cur", "-", domain="www.e-bloc.ro")
    session.cookies.set("index-luna-cur", month_str, domain="www.e-bloc.ro")
    session.cookies.set("asoc-cur", asociatie_id, domain="www.e-bloc.ro")

    print(f"Logging in as {config['username']}...", file=sys.stderr)
    phpsessid = login(session, config)
    print(f"Login successful. PHPSESSID={phpsessid}", file=sys.stderr)

    print(f"Fetching meter index for {assoc_key} {month_str}...", file=sys.stderr)
    index_data = fetch_index(session, asociatie_id, month_str)
    records = parse_records(index_data)
    apartments = build_apartments(records)
    print(f"Found {len(apartments)} apartments ({len(records)} meter readings).", file=sys.stderr)

    scara_totals, grand = compute_totals(apartments, scari)

    result = {
        "association": assoc_key,
        "association_name": assoc["name"],
        "month": month_str,
        "session_id": phpsessid,
        "n_apartamente": len(apartments),
        "scara_totals": scara_totals,
        "grand_total": grand,
        "apartments": apartments,
    }

    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
