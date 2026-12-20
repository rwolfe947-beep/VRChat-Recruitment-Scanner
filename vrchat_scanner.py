import csv
import html
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

import requests

VERSION = "1.2"
API_BASE = "https://api.vrchat.cloud/api/1"
PAGE_SIZE = 100
USER_AGENT = "VRChatRecruitmentScanner/1.2 (contact: YOUR_EMAIL)"

# Existing blacklist entries are migrated into settings.json on first run.
BLACKLISTED_GROUP_IDS = [
    "grp_7bbae82f-8fbd-406b-b558-326f53232399",
    "grp_2ecaafca-9248-4735-8727-3c8bc261b40b",
    "grp_12c6dc34-dcc8-4dd0-ac97-fa0526b52495",
    "grp_c0729471-c7a1-4c78-901c-e750bac47812",
    "grp_aa219876-a440-48b2-b2ac-fa79f2a15e29",
    "grp_4c960049-0084-421b-a88b-1ac5ae8714fa",
    "grp_20d13ef0-1d27-49e8-ab9b-3c9f6e0e9771",
    "grp_ff59f1ba-0296-4e3e-a393-7dc874ed56d6",
    "grp_f87f69d6-de5a-48dc-a3ad-7fdfbd6e9eb7",
    "grp_7b0edd61-77e9-4174-87ab-f5d1faf54f3b",
    "grp_27c66a90-e254-4628-88d1-8eaeaaec18c0",
]
ACCOUNT_IDS_TO_SCAN = []
BLACKLISTED_DISPLAY_NAMES = []
BLACKLISTED_USER_IDS = ["usr_1ff39da1-e95e-40fa-8fd3-43a30b99a58b"]

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"
SETTINGS_PATH = BASE_DIR / "settings.json"
HISTORY_PATH = REPORT_DIR / "scan_history.jsonl"

DEFAULT_SETTINGS = {
    "request_delay": 0.5,
    "max_retries": 5,
    "retry_backoff_seconds": 1.5,
    "timeout_seconds": 30,
    "page_size": PAGE_SIZE,
    "blacklist": []
}

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
GROUP_INFO_CACHE = {}
SETTINGS = {}
BLACKLIST = []
LOGGER = logging.getLogger("vrchat_scanner")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOGGER.setLevel(logging.INFO)
    if not LOGGER.handlers:
        handler = RotatingFileHandler(LOG_DIR / "scanner.log", maxBytes=1_000_000, backupCount=4, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        LOGGER.addHandler(handler)


def default_blacklist_entries():
    entries = []
    entries.extend({"type": "group", "value": x, "note": "Imported from previous script"} for x in BLACKLISTED_GROUP_IDS)
    entries.extend({"type": "user", "value": x, "note": "Imported from previous script"} for x in BLACKLISTED_USER_IDS)
    entries.extend({"type": "display_name", "value": x, "note": "Imported from previous script"} for x in BLACKLISTED_DISPLAY_NAMES)
    return entries


def load_settings():
    global SETTINGS, BLACKLIST
    if SETTINGS_PATH.exists():
        try:
            loaded = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ValueError("Settings root must be a JSON object")
            SETTINGS = {**DEFAULT_SETTINGS, **loaded}
            if not isinstance(SETTINGS.get("blacklist"), list):
                SETTINGS["blacklist"] = []
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"[WARNING] Could not read settings.json: {exc}. Creating fresh settings.")
            LOGGER.exception("Could not load settings")
            SETTINGS = dict(DEFAULT_SETTINGS)
            SETTINGS["blacklist"] = default_blacklist_entries()
    else:
        SETTINGS = dict(DEFAULT_SETTINGS)
        SETTINGS["blacklist"] = default_blacklist_entries()
    # Keep settings values safe and bounded.
    SETTINGS["request_delay"] = max(0.0, float(SETTINGS.get("request_delay", 0.5)))
    SETTINGS["max_retries"] = max(0, min(10, int(SETTINGS.get("max_retries", 5))))
    SETTINGS["retry_backoff_seconds"] = max(0.25, float(SETTINGS.get("retry_backoff_seconds", 1.5)))
    SETTINGS["timeout_seconds"] = max(5, min(120, int(SETTINGS.get("timeout_seconds", 30))))
    SETTINGS["page_size"] = max(1, min(100, int(SETTINGS.get("page_size", PAGE_SIZE))))
    BLACKLIST = SETTINGS["blacklist"]
    save_settings()


def save_settings():
    SETTINGS_PATH.write_text(json.dumps(SETTINGS, indent=4, ensure_ascii=False), encoding="utf-8")


def configure_authentication():
    auth_token = os.getenv("VRCHAT_AUTH_TOKEN")
    two_factor_cookie = os.getenv("VRCHAT_2FA_COOKIE")
    if not auth_token:
        print("\n[ERROR] VRCHAT_AUTH_TOKEN is not configured.")
        print('In PowerShell: $env:VRCHAT_AUTH_TOKEN="YOUR_AUTH_COOKIE"')
        return False
    session.cookies.set("auth", auth_token)
    if two_factor_cookie:
        session.cookies.set("twoFactorAuth", two_factor_cookie)
    return True


def api_get(endpoint, params=None):
    """GET with bounded retries for rate limits, transient HTTP errors and network failures."""
    url = f"{API_BASE}{endpoint}"
    retries = SETTINGS.get("max_retries", 5)
    backoff = SETTINGS.get("retry_backoff_seconds", 1.5)
    delay = SETTINGS.get("request_delay", 0.5)
    last_error = None

    for attempt in range(retries + 1):
        try:
            response = session.get(url, params=params, timeout=SETTINGS.get("timeout_seconds", 30))
            if delay:
                time.sleep(delay)

            if response.status_code in (401, 403):
                try:
                    details = response.json().get("error", {}).get("message", "")
                except (ValueError, AttributeError):
                    details = response.text[:250]
                raise RuntimeError(f"VRChat returned HTTP {response.status_code}: {details or 'Authentication/permission failure'}")

            if response.status_code == 429 or 500 <= response.status_code <= 599:
                if attempt >= retries:
                    response.raise_for_status()
                retry_after = response.headers.get("Retry-After")
                try:
                    wait = float(retry_after) if retry_after else backoff * (2 ** attempt)
                except ValueError:
                    wait = backoff * (2 ** attempt)
                wait = min(max(wait, 1.0), 60.0)
                print(f"\n[RETRY] HTTP {response.status_code}; retrying in {wait:.1f}s ({attempt + 1}/{retries}).")
                LOGGER.warning("HTTP %s for %s; retry %s/%s in %.1fs", response.status_code, endpoint, attempt + 1, retries, wait)
                time.sleep(wait)
                continue

            response.raise_for_status()
            try:
                return response.json()
            except ValueError as exc:
                raise RuntimeError("VRChat returned a response that was not valid JSON.") from exc

        except RuntimeError:
            raise
        except requests.RequestException as exc:
            last_error = exc
            if attempt >= retries:
                break
            wait = min(backoff * (2 ** attempt), 60.0)
            print(f"\n[RETRY] Network/API error; retrying in {wait:.1f}s ({attempt + 1}/{retries}).")
            LOGGER.warning("Request error for %s: %s; retry %s/%s", endpoint, exc, attempt + 1, retries)
            time.sleep(wait)

    message = f"API request failed after {retries + 1} attempt(s): {last_error}"
    if getattr(last_error, "response", None) is not None:
        message += f" | Response: {last_error.response.text[:250]}"
    raise RuntimeError(message) from last_error


def normalize(value):
    return str(value).strip() if value is not None else ""


def is_valid_user_id(user_id):
    return normalize(user_id).startswith("usr_")


def profile_url(user_id):
    return f"https://vrchat.com/home/user/{user_id}"


def group_url(group_id):
    return f"https://vrchat.com/home/group/{group_id}"


def get_group_info(group_id):
    group_id = normalize(group_id)
    if not group_id:
        return {"id": "", "name": "Unknown Group", "short_code": ""}
    if group_id in GROUP_INFO_CACHE:
        return GROUP_INFO_CACHE[group_id]
    try:
        data = api_get(f"/groups/{group_id}")
        info = {"id": group_id, "name": data.get("name", "Unknown Group"), "short_code": data.get("shortCode", "")} if isinstance(data, dict) else {"id": group_id, "name": "Name unavailable", "short_code": ""}
    except Exception as exc:
        print(f"\n[WARNING] Could not retrieve group {group_id}: {exc}")
        LOGGER.warning("Group lookup failed for %s: %s", group_id, exc)
        info = {"id": group_id, "name": "Name unavailable", "short_code": ""}
    GROUP_INFO_CACHE[group_id] = info
    return info


def get_group_details(membership):
    group_data = membership.get("group") or {}
    group_id = normalize(membership.get("groupId") or group_data.get("id") or membership.get("id"))
    if not group_id:
        return None
    name = membership.get("name") or group_data.get("name")
    if name:
        GROUP_INFO_CACHE[group_id] = {"id": group_id, "name": name, "short_code": membership.get("shortCode", "")}
    else:
        name = get_group_info(group_id)["name"]
    return {"group_id": group_id, "group_name": name, "group_url": group_url(group_id)}


def get_user(user_id):
    return api_get(f"/users/{user_id}")


def get_user_groups(user_id):
    data = api_get(f"/users/{user_id}/groups")
    if not isinstance(data, list):
        return []
    groups = []
    for membership in data:
        if isinstance(membership, dict):
            details = get_group_details(membership)
            if details:
                groups.append(details)
    return groups


def blacklist_matches(user_id, display_name, visible_groups):
    uid = normalize(user_id).casefold()
    display = normalize(display_name).casefold()
    group_ids = {normalize(g.get("value")).casefold() for g in BLACKLIST if g.get("type") == "group"}
    user_ids = {normalize(x.get("value")).casefold() for x in BLACKLIST if x.get("type") == "user"}
    names = {normalize(x.get("value")).casefold() for x in BLACKLIST if x.get("type") == "display_name"}
    matched_groups = [g for g in visible_groups if normalize(g.get("group_id")).casefold() in group_ids]
    matched_names = [display_name] if display and display in names else []
    matched_user = uid in user_ids
    matched_notes = []
    for entry in BLACKLIST:
        val = normalize(entry.get("value")).casefold()
        matched = ((entry.get("type") == "group" and val in {normalize(g.get("group_id")).casefold() for g in matched_groups})
                   or (entry.get("type") == "user" and val == uid and matched_user)
                   or (entry.get("type") == "display_name" and val == display and bool(matched_names)))
        if matched:
            matched_notes.append({"type": entry.get("type"), "value": entry.get("value"), "note": entry.get("note", "")})
    return matched_groups, matched_names, matched_user, matched_notes


def progress(current, total, label="Progress"):
    if total <= 0:
        return
    width = 28
    filled = int(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    pct = current / total * 100
    print(f"\r{label}: [{bar}] {current}/{total} ({pct:5.1f}%)", end="", flush=True)
    if current >= total:
        print()


def screen_account(user_id):
    user_id = normalize(user_id)
    if not is_valid_user_id(user_id):
        print(f"\n[ERROR] Invalid VRChat User ID: {user_id or '(empty)'}")
        return {"timestamp": utc_now(), "user_id": user_id, "display_name": "Invalid ID", "profile_url": "", "status": "ERROR", "error": "Invalid VRChat User ID.", "visible_groups": [], "matching_groups": [], "matching_display_names": [], "blacklisted_user_id": False, "blacklist_matches": []}
    print("\n" + "=" * 62 + f"\nScanning account: {user_id}\n" + "=" * 62)
    try:
        user = get_user(user_id)
        if not isinstance(user, dict):
            raise RuntimeError("VRChat returned no usable account information.")
        display_name = user.get("displayName", "Unknown")
        groups = get_user_groups(user_id)
        matching_groups, matching_names, matching_user, matched_notes = blacklist_matches(user_id, display_name, groups)
        flagged = bool(matching_groups or matching_names or matching_user)
        result = {
            "timestamp": utc_now(), "user_id": user_id, "display_name": display_name,
            "profile_url": profile_url(user_id), "status": "FLAGGED" if flagged else "CLEAR",
            "blacklisted_user_id": matching_user, "blacklisted_display_name": bool(matching_names),
            "matching_display_names": matching_names, "visible_groups_checked": len(groups),
            "visible_groups": groups, "matching_group_ids": [g["group_id"] for g in matching_groups],
            "matching_groups": matching_groups, "blacklist_matches": matched_notes
        }
        print_result(result)
        return result
    except KeyboardInterrupt:
        raise
    except Exception as exc:
        LOGGER.exception("Account scan failed for %s", user_id)
        print(f"\n[ERROR] Could not scan {user_id}: {exc}")
        return {"timestamp": utc_now(), "user_id": user_id, "display_name": "Unavailable", "profile_url": profile_url(user_id), "status": "ERROR", "error": str(exc), "visible_groups": [], "matching_groups": [], "matching_display_names": [], "blacklisted_user_id": False, "blacklist_matches": []}


def print_result(result):
    print("\nACCOUNT INFORMATION\n" + "-" * 44)
    print(f"Display Name: {result.get('display_name', 'Unknown')}\nUser ID:      {result.get('user_id', '')}\nProfile:      {result.get('profile_url', '')}")
    print("\nVISIBLE GROUP MEMBERSHIPS\n" + "-" * 44)
    for group in result.get("visible_groups", []):
        print(f"  {group['group_name']}\n    ID:   {group['group_id']}\n    Link: {group['group_url']}")
    if not result.get("visible_groups"):
        print("  No publicly visible groups returned.")
    print("\nBLACKLIST SCREENING\n" + "-" * 44)
    for match in result.get("blacklist_matches", []):
        print(f"[!] {match['type'].replace('_', ' ').upper()} MATCH: {match['value']}")
        if match.get("note"):
            print(f"    Note: {match['note']}")
    if result.get("status") == "FLAGGED":
        print("\nRESULT: FLAGGED FOR MANUAL REVIEW")
    elif result.get("status") == "ERROR":
        print("\nRESULT: SCAN ERROR")
    else:
        print("\nRESULT: NO CONFIGURED MATCHES FOUND")


def get_group_members(group_id):
    members, offset = [], 0
    page_size = SETTINGS.get("page_size", PAGE_SIZE)
    while True:
        data = api_get(f"/groups/{group_id}/members", params={"n": page_size, "offset": offset})
        if not isinstance(data, list) or not data:
            break
        members.extend(data)
        print(f"\rRetrieved {len(members)} group members...", end="", flush=True)
        if len(data) < page_size:
            break
        offset += len(data)
    print()
    return members


def scan_group(group_id):
    group_id = normalize(group_id)
    if not group_id.startswith("grp_"):
        print("\n[ERROR] Invalid VRChat Group ID.")
        return []
    results = []
    try:
        info = get_group_info(group_id)
        print(f"\nGroup: {info['name']}\nID: {group_id}\nLink: {group_url(group_id)}")
        members = get_group_members(group_id)
        print(f"Found {len(members)} members. Starting screening; press Ctrl+C to cancel.\n")
        for index, member in enumerate(members, 1):
            user = member.get("user") or {}
            user_id = member.get("userId") or user.get("id")
            if not user_id:
                continue
            progress(index, len(members), "Members scanned")
            results.append(screen_account(user_id))
        export_results(results, f"group_{group_id}")
        print_scan_summary(results)
        return results
    except KeyboardInterrupt:
        print("\n[!] Group scan cancelled by user. Saving completed results...")
        if results:
            export_results(results, f"group_{group_id}_partial")
            print_scan_summary(results)
        return results
    except Exception as exc:
        LOGGER.exception("Group scan failed for %s", group_id)
        print(f"\n[ERROR] Group scan failed: {exc}")
        return []


def scan_single_account(user_id=None):
    if user_id is None:
        user_id = input("\nPaste VRChat User ID: ").strip()
    if not is_valid_user_id(user_id):
        print("[ERROR] Invalid VRChat User ID. It should begin with 'usr_'.")
        return None
    result = screen_account(user_id)
    export_results([result], "single_account")
    return result


def scan_configured_accounts():
    ids = [normalize(x) for x in ACCOUNT_IDS_TO_SCAN if is_valid_user_id(x)]
    if not ids:
        print("\nNo valid account IDs configured in ACCOUNT_IDS_TO_SCAN.")
        return []
    results = []
    print(f"\nScanning {len(ids)} configured account(s). Press Ctrl+C to cancel.")
    try:
        for i, user_id in enumerate(ids, 1):
            progress(i, len(ids), "Accounts scanned")
            results.append(screen_account(user_id))
    except KeyboardInterrupt:
        print("\n[!] Batch scan cancelled. Saving completed results...")
    export_results(results, "batch_accounts")
    print_scan_summary(results)
    return results


def print_scan_summary(results):
    total = len(results)
    flagged = sum(r.get("status") == "FLAGGED" for r in results)
    clear = sum(r.get("status") == "CLEAR" for r in results)
    errors = sum(r.get("status") == "ERROR" for r in results)
    print("\nSCAN SUMMARY\n" + "-" * 44)
    print(f"Accounts processed: {total}\nFlagged for review: {flagged}\nNo matches:         {clear}\nErrors:             {errors}")


def load_history():
    records = []
    if not HISTORY_PATH.exists():
        return records
    with HISTORY_PATH.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                item = json.loads(line)
                if isinstance(item, dict):
                    records.append(item)
            except json.JSONDecodeError:
                LOGGER.warning("Skipped malformed line in scan history")
    return records


def account_history(user_id):
    matches = [r for r in load_history() if normalize(r.get("user_id")) == normalize(user_id)]
    matches.sort(key=lambda r: r.get("timestamp", ""))
    return matches


def compare_scans(old, new):
    old_groups = {g.get("group_id"): g.get("group_name", "Unknown") for g in old.get("visible_groups", [])}
    new_groups = {g.get("group_id"): g.get("group_name", "Unknown") for g in new.get("visible_groups", [])}
    added = sorted(set(new_groups) - set(old_groups))
    removed = sorted(set(old_groups) - set(new_groups))
    print("\nHISTORICAL COMPARISON\n" + "-" * 44)
    print(f"Previous scan: {old.get('timestamp', 'Unknown')} ({old.get('status', 'Unknown')})")
    print(f"Current scan:  {new.get('timestamp', 'Unknown')} ({new.get('status', 'Unknown')})")
    print("Newly visible groups:")
    for gid in added:
        print(f"  + {new_groups[gid]} ({gid})")
    if not added:
        print("  None")
    print("No longer visible groups:")
    for gid in removed:
        print(f"  - {old_groups[gid]} ({gid})")
    if not removed:
        print("  None")
    if old.get("status") != new.get("status"):
        print(f"Screening status changed: {old.get('status')} -> {new.get('status')}")
    else:
        print("Screening status unchanged.")


def history_menu():
    user_id = input("\nEnter User ID to view history: ").strip()
    records = account_history(user_id)
    if not records:
        print("No saved scans found for that User ID.")
        return
    print(f"\nFound {len(records)} historical scan(s):")
    for i, record in enumerate(records, 1):
        print(f"[{i}] {record.get('timestamp')} | {record.get('status')} | {record.get('display_name')}")
    latest = records[-1]
    choice = input("\n[R] Re-scan account, [C] compare the two latest saved scans, [Enter] return: ").strip().casefold()
    if choice == "r":
        fresh = scan_single_account(user_id)
        if fresh and fresh.get("status") != "ERROR":
            compare_scans(latest, fresh)
    elif choice == "c":
        if len(records) < 2:
            print("At least two saved scans are needed for a historical comparison.")
        else:
            compare_scans(records[-2], records[-1])



def compare_two_accounts():
    print("\nACCOUNT COMPARISON")
    first_id = input("First VRChat User ID: ").strip()
    second_id = input("Second VRChat User ID: ").strip()
    if not is_valid_user_id(first_id) or not is_valid_user_id(second_id):
        print("Both values must be valid VRChat User IDs beginning with 'usr_'.")
        return
    if first_id == second_id:
        print("Enter two different User IDs to compare.")
        return
    first = scan_single_account(first_id)
    second = scan_single_account(second_id)
    if not first or not second or first.get("status") == "ERROR" or second.get("status") == "ERROR":
        print("Could not compare both accounts because at least one scan failed.")
        return
    first_groups = {g.get("group_id"): g.get("group_name", "Unknown") for g in first.get("visible_groups", [])}
    second_groups = {g.get("group_id"): g.get("group_name", "Unknown") for g in second.get("visible_groups", [])}
    shared = sorted(set(first_groups) & set(second_groups))
    print("\nSHARED VISIBLE GROUP MEMBERSHIPS\n" + "-" * 44)
    if shared:
        for group_id in shared:
            print(f"  {first_groups[group_id]} ({group_id})")
    else:
        print("  No shared publicly visible group memberships were found.")
    print("\nThis comparison only identifies overlap in information returned by the API. Shared membership does not establish a relationship between account holders.")


def add_blacklist_entry():
    print("\nEntry types: 1=Group ID, 2=User ID, 3=Display name")
    kind = input("Select type: ").strip()
    type_map = {"1": "group", "2": "user", "3": "display_name"}
    if kind not in type_map:
        print("Invalid entry type.")
        return
    value = input("Enter value: ").strip()
    if not value:
        print("Value cannot be empty.")
        return
    expected = {"group": "grp_", "user": "usr_"}
    if type_map[kind] in expected and not value.startswith(expected[type_map[kind]]):
        print(f"That value should begin with {expected[type_map[kind]]!r}.")
        return
    duplicate = any(x.get("type") == type_map[kind] and normalize(x.get("value")).casefold() == value.casefold() for x in BLACKLIST)
    if duplicate:
        print("That entry is already in the blacklist.")
        return
    note = input("Internal note/reason (optional): ").strip()
    BLACKLIST.append({"type": type_map[kind], "value": value, "note": note, "added": utc_now()})
    save_settings()
    print("Blacklist entry added.")


def remove_blacklist_entry():
    if not BLACKLIST:
        print("Blacklist is empty.")
        return
    show_blacklist_summary()
    kind = input("Entry type (group/user/display_name): ").strip().casefold()
    value = input("Exact value to remove: ").strip()
    before = len(BLACKLIST)
    BLACKLIST[:] = [x for x in BLACKLIST if not (x.get("type") == kind and normalize(x.get("value")).casefold() == value.casefold())]
    if len(BLACKLIST) == before:
        print("No matching entry found.")
    else:
        save_settings()
        print("Blacklist entry removed.")


def show_blacklist_summary():
    print("\nBLACKLIST SUMMARY\n" + "=" * 60)
    if not BLACKLIST:
        print("No blacklist entries configured.")
        return
    for kind in ("group", "user", "display_name"):
        entries = [x for x in BLACKLIST if x.get("type") == kind]
        print(f"\n{kind.replace('_', ' ').upper()} ({len(entries)})\n" + "-" * 40)
        for entry in entries:
            value = entry.get("value", "")
            if kind == "group":
                info = get_group_info(value)
                print(f"  {info['name']} | {value} | {group_url(value)}")
            else:
                print(f"  {value}")
            if entry.get("note"):
                print(f"    Note: {entry['note']}")


def html_report(results, path, title):
    rows = []
    for r in results:
        status = html.escape(str(r.get("status", "UNKNOWN")))
        groups = "<br>".join(html.escape(g.get("group_name", "")) + " (" + html.escape(g.get("group_id", "")) + ")" for g in r.get("visible_groups", [])) or "None returned"
        matches = "<br>".join(html.escape(m.get("type", "")) + ": " + html.escape(m.get("value", "")) + (" — " + html.escape(m.get("note", "")) if m.get("note") else "") for m in r.get("blacklist_matches", [])) or "None"
        rows.append("<tr>" + "".join(f"<td>{v}</td>" for v in [html.escape(str(r.get("display_name", ""))), html.escape(str(r.get("user_id", ""))), status, str(r.get("visible_groups_checked", 0)), matches, groups]) + "</tr>")
    document = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#222;background:#f5f6f8}}main{{max-width:1200px;margin:auto;background:white;padding:28px;border-radius:10px}}h1{{margin-top:0}}.meta{{color:#555}}table{{border-collapse:collapse;width:100%;margin-top:22px}}th,td{{border:1px solid #ddd;padding:10px;text-align:left;vertical-align:top}}th{{background:#eef1f5}}tr:nth-child(even){{background:#fafafa}}.notice{{margin-top:22px;padding:12px;background:#fff7df;border-left:4px solid #d5a000}}</style></head><body><main><h1>{html.escape(title)}</h1><p class="meta">Generated {html.escape(utc_now())} | VRChat Recruitment Scanner {VERSION}</p><table><thead><tr><th>Display name</th><th>User ID</th><th>Status</th><th>Groups</th><th>Blacklist matches</th><th>Visible memberships</th></tr></thead><tbody>{''.join(rows)}</tbody></table><p class="notice">A blacklist match is an indicator for human review, not proof of identity, misconduct, or affiliation. Only API-visible information is represented.</p></main></body></html>'''
    path.write_text(document, encoding="utf-8")


def export_results(results, filename_prefix):
    if not results:
        print("\nNo results to export.")
        return
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    json_path = REPORT_DIR / f"{filename_prefix}_{stamp}.json"
    csv_path = REPORT_DIR / f"{filename_prefix}_{stamp}.csv"
    html_path = REPORT_DIR / f"{filename_prefix}_{stamp}.html"
    json_path.write_text(json.dumps(results, indent=4, ensure_ascii=False), encoding="utf-8")
    fields = ["timestamp", "display_name", "user_id", "profile_url", "status", "blacklisted_user_id", "blacklisted_display_name", "visible_groups_checked", "matching_group_ids", "error"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for result in results:
            row = dict(result)
            row["matching_group_ids"] = "; ".join(row.get("matching_group_ids", []))
            writer.writerow({k: row.get(k, "") for k in fields})
    with HISTORY_PATH.open("a", encoding="utf-8") as file:
        for result in results:
            file.write(json.dumps(result, ensure_ascii=False) + "\n")
    html_report(results, html_path, f"VRChat Screening Report — {filename_prefix}")
    # Also create a convenient latest individual report for a one-account scan.
    if len(results) == 1:
        safe_id = normalize(results[0].get("user_id", "account")).replace("/", "_").replace("\\", "_")
        individual_path = REPORT_DIR / f"account_{safe_id}_latest.html"
        html_report(results, individual_path, f"Account Report — {results[0].get('display_name', safe_id)}")
    print("\nREPORTS SAVED\n" + "-" * 44)
    print(f"JSON:    {json_path}\nCSV:     {csv_path}\nHTML:    {html_path}\nHistory: {HISTORY_PATH}")
    if len(results) == 1:
        print(f"Account: {individual_path}")
    LOGGER.info("Exported %s result(s) to %s", len(results), REPORT_DIR)


def settings_menu():
    print("\nCURRENT SETTINGS")
    for key in ("request_delay", "max_retries", "retry_backoff_seconds", "timeout_seconds", "page_size"):
        print(f"  {key}: {SETTINGS[key]}")
    print("\n1. Request delay (seconds)\n2. Maximum API retries\n3. Retry backoff (seconds)\n4. Request timeout (seconds)\n5. Return")
    choice = input("Select setting: ").strip()
    mapping = {"1": ("request_delay", float), "2": ("max_retries", int), "3": ("retry_backoff_seconds", float), "4": ("timeout_seconds", int)}
    if choice in mapping:
        key, converter = mapping[choice]
        try:
            value = converter(input(f"New value for {key}: ").strip())
            if value < 0:
                raise ValueError("Value cannot be negative")
            if key == "max_retries": value = min(value, 10)
            if key == "timeout_seconds": value = max(5, min(value, 120))
            if key == "retry_backoff_seconds": value = max(0.25, value)
            SETTINGS[key] = value
            save_settings()
            print("Setting saved.")
        except ValueError as exc:
            print(f"Invalid value: {exc}")


def show_menu():
    print("\n" + "=" * 62)
    print("             VRCHAT RECRUITMENT SCANNER")
    print(f"                       VERSION {VERSION}")
    print("=" * 62)
    print("[1] VRChat Group Scanner")
    print("[2] Scan Configured Account IDs (Batch)")
    print("[3] Show Blacklist Summary")
    print("[4] Scan Single Account (Paste User ID)")
    print("[5] Blacklist Management (Add/Remove)")
    print("[6] Account History / Re-scan / Compare")
    print("[7] Compare Two Accounts")
    print("[8] Settings")
    print("[9] Exit")
    print("=" * 62)


def main():
    setup_logging()
    load_settings()
    print("=" * 62 + f"\nVRCHAT RECRUITMENT SCREENING SCANNER\nVERSION {VERSION}\n" + "=" * 62)
    if not configure_authentication():
        return
    try:
        auth_user = api_get("/auth/user")
        if not isinstance(auth_user, dict):
            raise RuntimeError("Unexpected authentication response.")
        print(f"\n[OK] Authenticated as: {auth_user.get('displayName', 'Unknown')}")
        LOGGER.info("Authenticated successfully")
    except Exception as exc:
        LOGGER.error("Startup authentication failed: %s", exc)
        print(f"\n[ERROR] Startup authentication failed: {exc}")
        return
    while True:
        try:
            show_menu()
            choice = input("\nSelect an option: ").strip()
            if choice == "1":
                scan_group(input("Enter VRChat Group ID: ").strip())
            elif choice == "2":
                scan_configured_accounts()
            elif choice == "3":
                show_blacklist_summary()
            elif choice == "4":
                scan_single_account()
            elif choice == "5":
                print("\n[1] Add blacklist entry\n[2] Remove blacklist entry\n[3] Return")
                action = input("Select: ").strip()
                if action == "1": add_blacklist_entry()
                elif action == "2": remove_blacklist_entry()
            elif choice == "6":
                history_menu()
            elif choice == "7":
                compare_two_accounts()
            elif choice == "8":
                settings_menu()
            elif choice == "9":
                print("\nExiting scanner. Goodbye.")
                break
            else:
                print("Invalid option. Try again.")
            input("\nPress Enter to return to the menu...")
        except KeyboardInterrupt:
            print("\n[!] Operation cancelled. Returning to the main menu.")
            LOGGER.info("User cancelled current operation")
            continue


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nScanner interrupted. Exiting safely.")
    except Exception as exc:
        logging.getLogger("vrchat_scanner").exception("Fatal error")
        print(f"\n[FATAL ERROR] {exc}")
    if sys.stdin and sys.stdin.isatty():
        try:
            input("\nPress Enter to close...")
        except EOFError:
            pass
