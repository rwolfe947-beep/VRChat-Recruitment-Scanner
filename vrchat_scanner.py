import csv
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


# ============================================================
# VRCHAT RECRUITMENT SCREENING SCANNER
# VERSION 2.5
# ============================================================
# Add blacklist entries and batch-scan IDs in the sections below.
# Do NOT put your VRChat authentication cookie in this file.
# ============================================================


# ------------------------------------------------------------
# BLACKLISTED VRCHAT GROUP IDS
# ------------------------------------------------------------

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
    "grp_d07ba745-8150-48a9-9d5d-c58d14c16cb4",
    # "grp_12345678-1234-1234-1234-123456789abc",
]


# ------------------------------------------------------------
# VRCHAT ACCOUNT IDS TO SCAN IN BATCH MODE
# ------------------------------------------------------------

ACCOUNT_IDS_TO_SCAN = [
    # "usr_12345678-1234-1234-1234-123456789abc",
]


# ------------------------------------------------------------
# BLACKLISTED DISPLAY NAMES
# ------------------------------------------------------------

BLACKLISTED_DISPLAY_NAMES = [
    # "Example Display Name",
]


# ------------------------------------------------------------
# BLACKLISTED VRCHAT USER IDS
# ------------------------------------------------------------

BLACKLISTED_USER_IDS = [
    "usr_1ff39da1-e95e-40fa-8fd3-43a30b99a58b",
    # "usr_example-user-id",
]


# ------------------------------------------------------------
# SETTINGS
# ------------------------------------------------------------

API_BASE = "https://api.vrchat.cloud/api/1"
REQUEST_DELAY = 0.35
PAGE_SIZE = 100
REPORT_DIR = Path("reports")

# Replace YOUR_EMAIL with a contact email address.
USER_AGENT = "VRChatRecruitmentScanner/2.5 (contact: YOUR_EMAIL)"


# ============================================================
# GLOBALS
# ============================================================

session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
})

GROUP_INFO_CACHE = {}


# ============================================================
# AUTHENTICATION
# ============================================================

def configure_authentication():
    auth_token = os.getenv("VRCHAT_AUTH_TOKEN")
    two_factor_cookie = os.getenv("VRCHAT_2FA_COOKIE")

    if not auth_token:
        print("\n[ERROR] VRCHAT_AUTH_TOKEN is not configured.")
        print("\nIn PowerShell, enter:")
        print('$env:VRCHAT_AUTH_TOKEN="YOUR_AUTH_COOKIE"')
        return False

    # Use the same session for authentication and every API request.
    session.cookies.set("auth", auth_token)

    if two_factor_cookie:
        session.cookies.set("twoFactorAuth", two_factor_cookie)

    return True


# ============================================================
# GENERAL API FUNCTIONS
# ============================================================

def api_get(endpoint, params=None):
    url = f"{API_BASE}{endpoint}"

    try:
        response = session.get(url, params=params, timeout=30)
        time.sleep(REQUEST_DELAY)

        if response.status_code == 401:
            raise RuntimeError(
                "VRChat returned 401 Missing Credentials. "
                "The auth cookie may be expired, invalid, or not being accepted."
            )

        if response.status_code == 403:
            try:
                details = response.json().get("error", {}).get("message", "")
            except ValueError:
                details = response.text[:300]

            raise RuntimeError(
                f"VRChat returned 403 Forbidden. {details}".strip()
            )

        response.raise_for_status()
        return response.json()

    except requests.RequestException as error:
        body = ""
        if getattr(error, "response", None) is not None:
            body = error.response.text[:300]
        message = f"API request failed: {error}"
        if body:
            message += f" | Response: {body}"
        raise RuntimeError(message) from error


def normalize_group_id(group_id):
    if not group_id:
        return None
    return str(group_id).strip()


def normalize_user_id(user_id):
    if not user_id:
        return None
    return str(user_id).strip()


def is_valid_user_id(user_id):
    return bool(user_id and user_id.startswith("usr_"))


def profile_url(user_id):
    return f"https://vrchat.com/home/user/{user_id}"


def group_url(group_id):
    return f"https://vrchat.com/home/group/{group_id}"


# ============================================================
# GROUP INFORMATION
# ============================================================

def get_group_info(group_id):
    group_id = normalize_group_id(group_id)

    if not group_id:
        return {"id": "", "name": "Unknown Group", "short_code": ""}

    if group_id in GROUP_INFO_CACHE:
        return GROUP_INFO_CACHE[group_id]

    try:
        data = api_get(f"/groups/{group_id}")
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected group information response.")

        info = {
            "id": group_id,
            "name": data.get("name", "Unknown Group"),
            "short_code": data.get("shortCode", ""),
        }

    except Exception as error:
        print(f"\n[WARNING] Could not retrieve group {group_id}: {error}")
        info = {
            "id": group_id,
            "name": "Name unavailable",
            "short_code": "",
        }

    GROUP_INFO_CACHE[group_id] = info
    return info


def get_group_name(group_id):
    return get_group_info(group_id)["name"]


def get_group_details_for_membership(membership):
    group_data = membership.get("group") or {}

    group_id = normalize_group_id(
        membership.get("groupId")
        or group_data.get("id")
        or membership.get("id")
    )

    if not group_id:
        return None

    name = membership.get("name") or group_data.get("name")

    if name:
        GROUP_INFO_CACHE[group_id] = {
            "id": group_id,
            "name": name,
            "short_code": membership.get("shortCode", ""),
        }
    else:
        name = get_group_name(group_id)

    return {
        "group_id": group_id,
        "group_name": name,
        "group_url": group_url(group_id),
    }


# ============================================================
# USER INFORMATION
# ============================================================

def get_user(user_id):
    return api_get(f"/users/{user_id}")


def get_user_groups(user_id):
    data = api_get(f"/users/{user_id}/groups")

    if not isinstance(data, list):
        return []

    groups = []

    for membership in data:
        if not isinstance(membership, dict):
            continue

        details = get_group_details_for_membership(membership)
        if details:
            groups.append(details)

    return groups


# ============================================================
# BLACKLIST MATCHING
# ============================================================

def find_display_name_matches(display_name):
    if not display_name:
        return []

    blacklist = {
        name.strip().casefold()
        for name in BLACKLISTED_DISPLAY_NAMES
        if name and name.strip()
    }

    if display_name.strip().casefold() in blacklist:
        return [display_name]

    return []


def find_group_matches(visible_groups):
    blacklist = {
        normalize_group_id(group_id)
        for group_id in BLACKLISTED_GROUP_IDS
        if normalize_group_id(group_id)
    }

    return [
        group for group in visible_groups
        if group["group_id"] in blacklist
    ]


def is_blacklisted_user_id(user_id):
    normalized_id = (user_id or "").strip().casefold()

    blacklist = {
        uid.strip().casefold()
        for uid in BLACKLISTED_USER_IDS
        if uid and uid.strip()
    }

    return normalized_id in blacklist


# ============================================================
# ACCOUNT SCREENING
# ============================================================

def screen_account(user_id):
    user_id = normalize_user_id(user_id)

    if not is_valid_user_id(user_id):
        print(f"\n[ERROR] Invalid VRChat User ID: {user_id or '(empty)'}")
        print("A User ID should begin with 'usr_'.")
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id or "",
            "display_name": "Invalid ID",
            "profile_url": "",
            "status": "ERROR",
            "error": "Invalid VRChat User ID.",
            "blacklisted_user_id": False,
            "blacklisted_display_name": False,
            "matching_display_names": [],
            "visible_groups_checked": 0,
            "visible_groups": [],
            "matching_group_ids": [],
            "matching_groups": [],
        }

    print("\n" + "=" * 65)
    print(f"Scanning account: {user_id}")
    print("=" * 65)

    try:
        user = get_user(user_id)

        if not isinstance(user, dict):
            raise RuntimeError("VRChat returned no usable account information.")

        display_name = user.get("displayName", "Unknown")
        visible_groups = get_user_groups(user_id)

        matching_groups = find_group_matches(visible_groups)
        matching_names = find_display_name_matches(display_name)
        matching_user_id = is_blacklisted_user_id(user_id)

        flagged = bool(
            matching_groups
            or matching_names
            or matching_user_id
        )

        result = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id,
            "display_name": display_name,
            "profile_url": profile_url(user_id),
            "status": "FLAGGED" if flagged else "CLEAR",
            "blacklisted_user_id": matching_user_id,
            "blacklisted_display_name": bool(matching_names),
            "matching_display_names": matching_names,
            "visible_groups_checked": len(visible_groups),
            "visible_groups": visible_groups,
            "matching_group_ids": [
                group["group_id"] for group in matching_groups
            ],
            "matching_groups": matching_groups,
        }

        print_result(result)
        return result

    except Exception as error:
        print(f"\n[ERROR] Could not scan {user_id}: {error}")

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id,
            "display_name": "Unavailable",
            "profile_url": profile_url(user_id),
            "status": "ERROR",
            "error": str(error),
            "blacklisted_user_id": False,
            "blacklisted_display_name": False,
            "matching_display_names": [],
            "visible_groups_checked": 0,
            "visible_groups": [],
            "matching_group_ids": [],
            "matching_groups": [],
        }


# ============================================================
# RESULT DISPLAY
# ============================================================

def print_result(result):
    print("\nACCOUNT INFORMATION")
    print("-" * 45)
    print(f"Display Name: {result['display_name']}")
    print(f"User ID:      {result['user_id']}")
    print(f"Profile:      {result['profile_url']}")

    print("\nVISIBLE GROUP MEMBERSHIPS")
    print("-" * 45)

    if result["visible_groups"]:
        for group in result["visible_groups"]:
            print(f"  {group['group_name']}")
            print(f"    ID:   {group['group_id']}")
            print(f"    Link: {group['group_url']}")
    else:
        print("  No publicly visible groups returned.")

    print("\nBLACKLIST SCREENING")
    print("-" * 45)

    if result.get("blacklisted_user_id"):
        print("[!] BLACKLISTED USER ID MATCH")
        print(f"  User ID: {result['user_id']}")

    if result.get("matching_groups"):
        print("[!] BLACKLISTED GROUP MATCH")
        for group in result["matching_groups"]:
            print(f"  Group Name: {group['group_name']}")
            print(f"  Group ID:   {group['group_id']}")
            print(f"  Group Link: {group['group_url']}")

    if result.get("matching_display_names"):
        print("[!] BLACKLISTED DISPLAY NAME MATCH")
        for name in result["matching_display_names"]:
            print(f"  Display Name: {name}")

    if result["status"] == "FLAGGED":
        print("\nRESULT: FLAGGED FOR MANUAL REVIEW")
    elif result["status"] == "ERROR":
        print("\nRESULT: SCAN ERROR")
    else:
        print("\nRESULT: NO MATCHES FOUND")


# ============================================================
# GROUP MEMBER SCANNER
# ============================================================

def get_group_members(group_id):
    members = []
    offset = 0

    while True:
        data = api_get(
            f"/groups/{group_id}/members",
            params={"n": PAGE_SIZE, "offset": offset},
        )

        if not isinstance(data, list) or not data:
            break

        members.extend(data)
        print(f"\rRetrieved {len(members)} group members...", end="")

        if len(data) < PAGE_SIZE:
            break

        offset += len(data)

    print()
    return members


def scan_group(group_id):
    group_id = normalize_group_id(group_id)

    if not group_id or not group_id.startswith("grp_"):
        print("\n[ERROR] Invalid VRChat Group ID.")
        return []

    print("\n" + "=" * 65)
    print(f"GROUP SCANNER: {group_id}")
    print("=" * 65)

    try:
        info = get_group_info(group_id)

        print(f"Group Name: {info['name']}")
        print(f"Group ID:   {group_id}")
        print(f"Group Link: {group_url(group_id)}")

        members = get_group_members(group_id)

        print(f"\nFound {len(members)} members.")
        print("\nBeginning account screening...\n")

        results = []

        for index, member in enumerate(members, start=1):
            member_user = member.get("user") or {}
            user_id = member.get("userId") or member_user.get("id")

            if not user_id:
                continue

            print(f"\n[{index}/{len(members)}]")
            result = screen_account(user_id)
            results.append(result)

        export_results(results, f"group_{group_id}")
        return results

    except Exception as error:
        print(f"\n[ERROR] Group scan failed: {error}")
        return []


# ============================================================
# INDIVIDUAL ACCOUNT SCANNERS
# ============================================================

def scan_single_account():
    print("\n" + "=" * 65)
    print("SINGLE ACCOUNT SCANNER")
    print("=" * 65)

    user_id = input("\nPaste VRChat User ID: ").strip()

    if not is_valid_user_id(user_id):
        print("\n[ERROR] Invalid VRChat User ID. It should begin with 'usr_'.")
        return

    result = screen_account(user_id)
    if result:
        export_results([result], "single_account_scan")


def scan_configured_accounts():
    account_ids = [
        normalize_user_id(user_id)
        for user_id in ACCOUNT_IDS_TO_SCAN
        if normalize_user_id(user_id)
    ]

    # Ignore commented examples or accidental placeholders.
    account_ids = [
        user_id for user_id in account_ids
        if is_valid_user_id(user_id)
    ]

    if not account_ids:
        print("\nNo valid account IDs configured.")
        print("Add IDs under ACCOUNT_IDS_TO_SCAN at the top of the file.")
        return []

    results = []

    for index, user_id in enumerate(account_ids, start=1):
        print(f"\nAccount {index} of {len(account_ids)}")
        results.append(screen_account(user_id))

    export_results(results, "account_scan")
    return results


# ============================================================
# BLACKLIST SUMMARY
# ============================================================

def show_blacklist_summary():
    print("\n" + "=" * 65)
    print("BLACKLIST SUMMARY")
    print("=" * 65)

    print("\nBLACKLISTED GROUPS")
    print("-" * 45)

    if BLACKLISTED_GROUP_IDS:
        for group_id in BLACKLISTED_GROUP_IDS:
            group_id = normalize_group_id(group_id)
            info = get_group_info(group_id)
            print(f"  {info['name']}")
            print(f"    ID:   {group_id}")
            print(f"    Link: {group_url(group_id)}")
    else:
        print("  No group IDs configured.")

    print("\nBLACKLISTED DISPLAY NAMES")
    print("-" * 45)

    if BLACKLISTED_DISPLAY_NAMES:
        for name in BLACKLISTED_DISPLAY_NAMES:
            print(f"  - {name}")
    else:
        print("  No display names configured.")

    print("\nBLACKLISTED USER IDS")
    print("-" * 45)

    if BLACKLISTED_USER_IDS:
        for user_id in BLACKLISTED_USER_IDS:
            print(f"  - {user_id}")
    else:
        print("  No user IDs configured.")

    print("\nACCOUNTS CONFIGURED FOR BATCH SCANNING")
    print("-" * 45)

    if ACCOUNT_IDS_TO_SCAN:
        for user_id in ACCOUNT_IDS_TO_SCAN:
            print(f"  - {user_id}")
    else:
        print("  No account IDs configured.")


# ============================================================
# REPORT EXPORT
# ============================================================

def export_results(results, filename_prefix):
    if not results:
        print("\nNo results to export.")
        return

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = REPORT_DIR / f"{filename_prefix}_{timestamp}.json"
    csv_path = REPORT_DIR / f"{filename_prefix}_{timestamp}.csv"
    history_path = REPORT_DIR / "scan_history.jsonl"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    fields = [
        "timestamp",
        "display_name",
        "user_id",
        "profile_url",
        "status",
        "blacklisted_user_id",
        "blacklisted_display_name",
        "matching_display_names",
        "visible_groups_checked",
        "visible_groups",
        "matching_group_ids",
        "matching_groups",
        "error",
    ]

    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for result in results:
            row = result.copy()

            row["matching_display_names"] = "; ".join(
                row.get("matching_display_names", [])
            )
            row["matching_group_ids"] = "; ".join(
                row.get("matching_group_ids", [])
            )
            row["matching_groups"] = "; ".join(
                f"{group['group_name']} ({group['group_id']})"
                for group in row.get("matching_groups", [])
            )
            row["visible_groups"] = "; ".join(
                f"{group['group_name']} ({group['group_id']})"
                for group in row.get("visible_groups", [])
            )

            writer.writerow({
                field: row.get(field, "")
                for field in fields
            })

    with history_path.open("a", encoding="utf-8") as file:
        for result in results:
            file.write(json.dumps(result, ensure_ascii=False) + "\n")

    print("\nREPORTS SAVED")
    print("-" * 45)
    print(f"JSON:    {json_path}")
    print(f"CSV:     {csv_path}")
    print(f"History: {history_path}")


# ============================================================
# MENU
# ============================================================

def show_menu():
    print("\n")
    print("=" * 65)
    print("             VRCHAT RECRUITMENT SCANNER")
    print("                       VERSION 1.1")
    print("=" * 65)

    print("\n[1] VRChat Group Scanner")
    print("[2] Scan Configured Account IDs (Batch)")
    print("[3] Show Blacklist Summary")
    print("[4] Scan Single Account (Paste User ID)")
    print("[5] Exit")

    print("\n" + "=" * 65)


def main():
    print("=" * 65)
    print("VRCHAT RECRUITMENT SCREENING SCANNER")
    print("VERSION 2.5")
    print("=" * 65)

    if not configure_authentication():
        input("\nPress Enter to exit...")
        return

    try:
        # Verify authentication before displaying the menu.
        auth_user = api_get("/auth/user")
        if not isinstance(auth_user, dict):
            raise RuntimeError("VRChat returned an unexpected authentication response.")

        print(
            "\n[OK] VRChat authentication successful."
            f" Logged in as: {auth_user.get('displayName', 'Unknown')}"
        )

    except Exception as error:
        print(f"\n[ERROR] Authentication failed: {error}")
        input("\nPress Enter to exit...")
        return

    while True:
        show_menu()
        choice = input("\nSelect an option: ").strip()

        if choice == "1":
            group_id = input("\nEnter the VRChat group ID: ").strip()
            if group_id:
                scan_group(group_id)
            else:
                print("\nNo group ID entered.")

        elif choice == "2":
            scan_configured_accounts()

        elif choice == "3":
            show_blacklist_summary()

        elif choice == "4":
            scan_single_account()

        elif choice == "5":
            print("\nExiting scanner. Goodbye.")
            break

        else:
            print("\nInvalid option. Try again.")

        input("\nPress Enter to return to the menu...")


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nScanner interrupted.")
    except Exception as error:
        print(f"\n[FATAL ERROR] {error}")

    input("\nPress Enter to close...")
