# VRChat Recruitment Scanner

A small Python utility for screening VRChat accounts and group memberships against a locally maintained blacklist.

Built for recruitment screening, group moderation, and keeping track of who might be associated with groups your organization wants to avoid.

**Current Version:** 1.0
*If you find any bugs please tell me here.*

---

## What Does It Do?

The VRChat Recruitment Scanner checks accounts against a list of blacklisted VRChat groups and display names.

Features include:

- Scan individual VRChat accounts.
- Scan members of an entire VRChat group.
- Check publicly visible group memberships.
- Automatically retrieve VRChat group names from their IDs.
- Display group IDs, names, and profile links.
- Check display names against a blacklist.
- Export scan results to JSON and CSV.
- Maintain a historical scan log.
- Cache group information to reduce repeated API requests.

## Requirements

Before getting started, you'll need:

- Windows, macOS, or Linux.
- Python 3.10 or newer.
- An internet connection.
- A VRChat account.
- A valid VRChat authentication cookie.

Install the required Python package:

```bash
py -m pip install requests
```

On macOS or Linux, you may need:

```bash
python3 -m pip install requests
```

## Installation

1. Download or clone this repository.
2. Extract the files if downloaded as a ZIP.
3. Open the project folder.
4. Open `vrchat_scanner.py` in your preferred editor.
5. Configure your blacklist and account IDs.

You can clone the repository using:

```bash
git clone YOUR-REPOSITORY-URL
```

Or download the ZIP directly from GitHub.

## Configuration

All screening information is configured directly inside `vrchat_scanner.py`.

You do not need to manually enter every account ID through the terminal.

### 1. Blacklisted Group IDs

Find this section near the top of the script:

```python
BLACKLISTED_GROUP_IDS = [
    "grp_example-group-id",
]
```

Add the VRChat group IDs you want the scanner to look for.

### 2. Accounts to Scan

Find:

```python
ACCOUNT_IDS_TO_SCAN = [
    "usr_example-account-id",
]
```

Add the VRChat user IDs you want to screen.

The scanner will process every account listed here when you select option 2.

### 3. Blacklisted Display Names

Find:

```python
BLACKLISTED_DISPLAY_NAMES = [
    "Example Display Name",
]
```

Add any display names you want the scanner to flag.

**Note:** Display names can change and are not permanent identifiers. Treat matches as a reason to review an account, not proof of identity.

## Authentication

The scanner uses your VRChat authentication cookie to access the API.

For security reasons, authentication details are not stored directly in the Python source code.

### Windows PowerShell

Set your authentication cookie:

```powershell
$env:VRCHAT_AUTH_TOKEN="YOUR_AUTH_COOKIE"
```

If your session requires a valid 2FA cookie, you can also configure:

```powershell
$env:VRCHAT_2FA_COOKIE="YOUR_2FA_COOKIE"
```

These variables apply to the current PowerShell session.

**Important:**
- Never upload your authentication cookie to GitHub.
- Never share your authentication cookie with anyone.
- Do not confuse a 2FA cookie with the six-digit code from an authenticator app.
- If your session expires, you may need to authenticate again.

## Running the Scanner

Open PowerShell in the project directory and run:

```powershell
py vrchat_scanner.py
```

After successful authentication, the scanner will display its main menu.

## Main Menu

```text
=============================================================
             VRCHAT RECRUITMENT SCANNER
                       VERSION 2.4
=============================================================

[1] VRChat Group Scanner
[2] Scan Configured Account IDs
[3] Show Blacklist Summary
[4] Exit

=============================================================
```

### Option 1 — VRChat Group Scanner

Scans the members of a VRChat group.

You'll be prompted to enter a group ID.

The scanner retrieves the group's members and checks each account against your configured blacklist.

### Option 2 — Scan Configured Account IDs

Scans every account listed under `ACCOUNT_IDS_TO_SCAN`.

This is useful when screening individual people during recruitment.

### Option 3 — Show Blacklist Summary

Displays your configured blacklist, including group names when they can be retrieved from VRChat.

### Option 4 — Exit

Closes the scanner.

## Understanding Results

The scanner checks each account for:

- Blacklisted group memberships.
- Blacklisted display names.
- Other publicly visible group memberships.

A flagged account will display the matching group information.

Example:

```text
BLACKLIST SCREENING
---------------------------------------------

[!] BLACKLISTED GROUP MATCH

  Group Name: Example Group
  Group ID:   grp_example-group-id
  Group Link: https://vrchat.com/home/group/grp_example-group-id

RESULT: FLAGGED FOR MANUAL REVIEW
```

A clean result means no configured blacklist matches were found among the information visible to the scanner.

It does not guarantee that an account has no other group affiliations.

## Reports

After a scan, the scanner automatically creates a `reports` folder.

It contains:

| File | Description |
|---|---|
| JSON | Full scan results, including group details |
| CSV | Spreadsheet-friendly scan results |
| scan_history.jsonl | Historical records from previous scans |

Reports are timestamped so multiple scans can be kept without overwriting previous reports.

## Limitations

This project relies on information available through the VRChat API.

A few things to keep in mind:

- Private or hidden memberships may not be visible.
- API access can be restricted.
- Authentication cookies can expire.
- Display names can change.
- A blacklist match should be manually reviewed before making recruitment decisions.
- API availability and response formats can change over time.

The scanner is a screening aid, not a guarantee of someone's identity or affiliations.

## Disclaimer

This project is an independently developed community utility.

It is not affiliated with, endorsed by, or officially supported by VRChat Inc.

Use responsibly and respect VRChat's API policies and applicable privacy rules.

---

*Built for recruitment screening. Because checking the guest list beforehand never hurts.*
