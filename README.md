## Disclaimer & Liability

This software is provided **"AS IS"**, without warranties or guarantees of any kind. By downloading, using, modifying, or distributing this software, you acknowledge and agree to the following:

- **Misuse:** The developer is not responsible or liable for any misuse of this software, including harassment, targeted monitoring, abuse, discrimination, or any other malicious or unauthorized activity carried out using it.

- **User Responsibility:** You are solely responsible for how you use this software and for ensuring that your use complies with VRChat's Terms of Service, applicable laws, and any other relevant rules or policies.

- **Code Modifications:** This software contains designated configuration areas intended for users to customize, including Account IDs, Group IDs, User IDs, display names, and other explicitly identified settings. Users are expected to make changes only within these designated areas unless they understand the code and the potential consequences of modifying it. The developer is not responsible for errors, crashes, unexpected behavior, security issues, or loss of functionality resulting from modifications made outside the designated configuration areas, including altering, removing, or rewriting existing code. Any modifications beyond the documented customization points are made entirely at the user's own risk.

- **Troubleshooting Modified Code:** Support is not guaranteed for modified versions of this software. If you alter code, settings, or dependencies and something breaks as a result, the developer is under no obligation to troubleshoot or repair those changes.

- **Unauthorized Repurposing & Complete Rewrites:** This software is intended solely for its stated VRChat recruitment screening and moderation-related purposes. The developer does not authorize or endorse repurposing this project for avatar ripping, avatar theft, asset extraction, unauthorized downloading, or other activities outside its intended functionality. If a user substantially modifies, rewrites, or repurposes this software to perform such activities, the developer is not responsible for the resulting actions, damages, claims, or consequences. Any such modifications and their use are entirely the responsibility of the individual who made them.

- **No Guarantee of Accuracy:** Scan results are based on information made available through the VRChat API. Results may be incomplete, outdated, or inaccurate and should not be treated as definitive proof of a user's affiliations, behavior, or intentions.

By using this software, you accept responsibility for your actions and any consequences resulting from its use or modification.

**The developer reserves the right to decline support for modified, misconfigured, or improperly used versions of this software.**


# VRChat Recruitment Scanner

A Python utility for screening VRChat accounts and publicly visible group memberships against a locally maintained blacklist.

Built for recruitment screening, group moderation, and keeping track of accounts that may be associated with groups your organization wants to avoid.

**Current Version:** 1.2

---

## What Does It Do?

The VRChat Recruitment Scanner checks accounts against configurable blacklists of VRChat groups, User IDs, and display names.

Features include:

- Scan individual VRChat accounts by pasting a User ID into the terminal.
- Scan multiple configured VRChat accounts.
- Scan members of an entire VRChat group.
- Check publicly visible group memberships.
- Automatically retrieve VRChat group names from their IDs.
- Display group IDs, names, and profile links.
- Check display names against a blacklist.
- Check User IDs against a blacklist.
- Add and remove blacklist entries directly through the terminal.
- Attach internal notes to blacklist entries.
- View historical account scan records.
- Re-scan previously checked accounts.
- Compare previous and current account scans.
- Compare two accounts for shared publicly visible group memberships.
- Generate JSON, CSV, and HTML reports.
- Generate individual account reports.
- Display scan summaries and progress indicators.
- Automatically retry certain failed API requests.
- Configure request delays, retry limits, and timeouts.
- Maintain rotating application logs.

## Requirements

Before getting started, you'll need:

- Windows, macOS, or Linux.
- Python 3.10 or newer.
- An internet connection.
- A VRChat account.
- A valid VRChat authentication cookie.

Install the required Python package:

**Windows:**
```powershell
py -m pip install requests
```

**macOS or Linux:**
```bash
python3 -m pip install requests
```

## Installation

1. Download or clone this repository.
2. Extract the files if downloaded as a ZIP.
3. Open the project folder.
4. Open `vrchat_scanner.py` in your preferred editor.
5. Configure your blacklist and account IDs if desired.

Clone the repository using:
```bash
git clone YOUR-REPOSITORY-URL
```

Or download the ZIP directly from GitHub.

## Windows: OneDrive Desktop Fix

**Having trouble finding your Desktop folder in PowerShell?**

Windows sometimes redirects the Desktop folder into OneDrive. This means commands such as:
```powershell
cd Desktop
```

may fail with a directory-not-found error.

Instead of manually guessing where Windows put your Desktop folder, use:
```powershell
[Environment]::GetFolderPath("Desktop")
```

This retrieves the actual Desktop location Windows is using.

### Navigate to your Desktop automatically

```powershell
$desktop = [Environment]::GetFolderPath("Desktop")
Set-Location $desktop
```

### Navigate to the scanner folder

If you extracted the project into a folder named `VRChatScanner` on your Desktop:

```powershell
$desktop = [Environment]::GetFolderPath("Desktop")
Set-Location "$desktop\VRChatScanner"
```

### Run the scanner

Once you're in the folder containing the Python file:

```powershell
py vrchat_scanner.py
```

**Tip:** You can also open the project folder in File Explorer, click the address bar, type `powershell`, and press Enter. This opens PowerShell directly in that folder.

## Configuration

The scanner uses a combination of built-in defaults and a generated `settings.json` file.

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

Add the VRChat User IDs you want to screen.

The scanner processes every account listed here when you select option 2.

### 3. Blacklisted Display Names

```python
BLACKLISTED_DISPLAY_NAMES = [
    "Example Display Name",
]
```

Add display names you want the scanner to flag.

**Note:** Display names can change and are not permanent identifiers. Treat matches as a reason to review an account, not proof of identity.

### 4. Blacklisted User IDs

```python
BLACKLISTED_USER_IDS = [
    "usr_example-account-id",
]
```

Add specific VRChat User IDs you want the scanner to flag.

User IDs are more reliable than display names for identifying a specific account.

### 5. Managing the Blacklist

Version 1.2 introduces terminal-based blacklist management.

You can now:

- Add a Group ID.
- Add a User ID.
- Add a display name.
- Attach an optional internal note.
- Remove an existing entry.

Blacklist entries are saved in `settings.json`, so you no longer need to edit the Python file every time you want to update your managed blacklist.

Existing blacklist entries from the previous script are imported into the settings file on its first run.

**Important:** Keep a backup of your existing script and configuration before upgrading.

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
==============================================================
             VRCHAT RECRUITMENT SCANNER
                       VERSION 1.2
==============================================================

[1] VRChat Group Scanner
[2] Scan Configured Account IDs (Batch)
[3] Show Blacklist Summary
[4] Scan Single Account (Paste User ID)
[5] Blacklist Management (Add/Remove)
[6] Account History / Re-scan / Compare
[7] Compare Two Accounts
[8] Settings
[9] Exit

==============================================================
```

### Option 1 — VRChat Group Scanner

Scans the members of a VRChat group.

You'll be prompted to enter a Group ID.

The scanner retrieves the group's members and checks each account against your configured blacklist.

A progress indicator displays the scan's progress.

### Option 2 — Scan Configured Account IDs

Scans every account listed under `ACCOUNT_IDS_TO_SCAN`.

Useful when screening multiple people during recruitment.

### Option 3 — Show Blacklist Summary

Displays your configured blacklist entries, including group names when they can be retrieved from VRChat.

Internal notes are displayed alongside their associated entries.

### Option 4 — Single Account Scanner

Allows you to paste a VRChat User ID directly into the terminal.

You no longer need to open the Python file and edit `ACCOUNT_IDS_TO_SCAN` every time you want to screen an individual account.

The scanner retrieves available account information and checks it against your configured blacklist.

### Option 5 — Blacklist Management

Manage your blacklist without editing the Python source code.

Available actions:

- Add an entry.
- Remove an entry.
- Attach an internal note to a new entry.

Supported entry types:

- Group ID.
- User ID.
- Display name.

Changes are saved to `settings.json`.

### Option 6 — Account History / Re-scan / Compare

Search the historical scan records for a specific User ID.

You can:

- View previous scan dates and results.
- Re-scan an account.
- Compare the two latest saved scans.

Historical comparisons can identify newly visible group memberships, memberships that are no longer visible, and changes in screening status.

### Option 7 — Compare Two Accounts

Enter two VRChat User IDs to compare their publicly visible group memberships.

The scanner identifies groups that appear in both accounts.

**Important:** Shared group memberships do not establish a relationship between account holders or prove misconduct.

### Option 8 — Settings

Adjust scanner behavior without editing the Python source code.

Available settings:

| Setting | Description |
|---|---|
| Request Delay | Delay between API requests |
| Maximum API Retries | Number of retry attempts |
| Retry Backoff | Delay between retry attempts |
| Request Timeout | Maximum time allowed for a request |

Settings are saved in `settings.json`.

### Option 9 — Exit

Closes the scanner.

## API Reliability and Error Handling

Version 1.2 introduces automatic API retries.

The scanner can retry requests affected by:

- HTTP 429 rate limiting.
- Temporary HTTP 5xx server errors.
- Network and connection failures.

The retry system uses configurable delays and exponential backoff, with support for the server's `Retry-After` header.

Authentication and permission errors such as HTTP 401 and 403 are reported rather than repeatedly retried.

The scanner also provides more detailed error messages to help identify connection, authentication, and API issues.

## Understanding Results

The scanner checks each account for:

- Blacklisted group memberships.
- Blacklisted display names.
- Blacklisted User IDs.
- Other publicly visible group memberships.

Possible screening statuses:

| Status | Meaning |
|---|---|
| FLAGGED | One or more configured blacklist matches were found. |
| CLEAR | No configured blacklist matches were found. |
| ERROR | The account could not be successfully scanned. |

A flagged account should be reviewed manually.

A clean result does not guarantee that an account has no other group affiliations.

## Reports

After a scan, the scanner automatically creates a `reports` folder.

It contains:

| File | Description |
|---|---|
| JSON | Full structured scan results |
| CSV | Spreadsheet-friendly scan results |
| HTML | Browser-readable screening report |
| scan_history.jsonl | Historical scan records |

Individual account scans also generate a convenient latest report named:

```text
account_USER_ID_latest.html
```

HTML reports can be opened in any modern web browser.

Reports use timestamps to prevent new scans from overwriting previous results.

## Application Logs

Version 1.2 introduces a dedicated `logs` folder.

The scanner records application events, authentication results, API failures, retries, and other useful diagnostic information.

Log files are rotated automatically to prevent unlimited growth.

The main log file is:

```text
logs/scanner.log
```

## Project Structure

After running the scanner, your project folder should look similar to this:

```text
VRChatScanner/
│
├── vrchat_scanner.py
├── settings.json
│
├── reports/
│   ├── scan_history.jsonl
│   ├── screening reports
│   └── individual account reports
│
└── logs/
    └── scanner.log
```

`settings.json`, `reports`, and `logs` are created automatically when needed.

Keep `settings.json` backed up if you want to preserve your managed blacklist and custom settings.

## Limitations

This project relies on information available through the VRChat API.

A few things to keep in mind:

- Private or hidden memberships may not be visible.
- API access can be restricted.
- Authentication cookies can expire.
- Display names can change.
- API availability and response formats can change over time.
- Historical comparisons only compare information saved by this scanner.
- Shared group memberships do not establish a relationship between account holders.
- A blacklist match should be manually reviewed before making recruitment decisions.

The scanner is a screening aid, not a guarantee of someone's identity or affiliations.

## Disclaimer

This project is an independently developed community utility.

It is not affiliated with, endorsed by, or officially supported by VRChat Inc.

Use responsibly and respect VRChat's API policies and applicable privacy rules.

---

*Built for recruitment screening. Because checking the guest list beforehand never hurts.*
