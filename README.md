# VRChat Recruitment Scanner

**Version 1.1**

A Python-based VRChat recruitment screening tool designed to help identify accounts that match configured blacklists through publicly accessible VRChat account and group information.

## Features

- **Individual Account Scanner:** Paste a VRChat User ID directly into the terminal to scan an account.
- **Batch Account Scanner:** Scan multiple accounts using the `ACCOUNT_IDS_TO_SCAN` list in the configuration.
- **Group Scanner:** Scan members of a VRChat group, with pagination support.
- **Group Blacklisting:** Identify accounts belonging to configured blacklisted groups.
- **User ID Blacklisting:** Identify specific VRChat accounts using their unique User IDs.
- **Display Name Blacklisting:** Identify accounts matching configured display names.
- **Group Name Lookup:** Retrieve and display group names alongside their IDs.
- **Profile Links:** Display direct links to scanned VRChat profiles and groups.
- **Report Generation:** Export scan results into JSON and CSV files.
- **Scan History:** Maintain a historical JSONL record of completed scans.

## Requirements

- Windows, Linux, or macOS
- Python 3.10 or newer
- A VRChat account
- VRChat authentication cookie

## Installation

Clone or download the repository.

Install the required dependency:

```bash
py -m pip install requests
```

## Configuration

Open `vrchat_scanner.py`.

At the top of the file, you can configure the scanner's blacklists and batch scanning accounts.

### Blacklisted Group IDs

```python
BLACKLISTED_GROUP_IDS = [
    "grp_example-group-id",
]
```

Add the VRChat group IDs you want the scanner to identify.

### Batch Account Scanning

```python
ACCOUNT_IDS_TO_SCAN = [
    "usr_example-user-id",
]
```

Add as many account IDs as needed. These accounts will be scanned when you select the batch scanning option.

### Blacklisted Display Names

```python
BLACKLISTED_DISPLAY_NAMES = [
    "Example Name",
]
```

Display names are compared without regard to capitalization.

### Blacklisted User IDs

```python
BLACKLISTED_USER_IDS = [
    "usr_example-user-id",
]
```

User IDs are compared independently of display names. Changing a display name will not bypass a User ID match.

## Authentication Setup

The scanner uses environment variables to authenticate with the VRChat API.

**Do not place authentication cookies directly into the Python source code.**

### Windows PowerShell

Set your VRChat authentication cookie:

```powershell
$env:VRCHAT_AUTH_TOKEN="YOUR_AUTH_COOKIE"
```

If required, you can also configure your two-factor authentication cookie:

```powershell
$env:VRCHAT_2FA_COOKIE="YOUR_2FA_COOKIE"
```

These variables apply to the current PowerShell session.

Keep your authentication cookies private. Never upload them to GitHub or share them publicly.

## Running the Scanner

Open PowerShell in the directory containing `vrchat_scanner.py`.

Run:

```powershell
py vrchat_scanner.py
```

The scanner will verify authentication before displaying the main menu.

## Main Menu

```text
=================================================
          VRCHAT RECRUITMENT SCANNER
                    VERSION 1.1
=================================================

[1] VRChat Group Scanner
[2] Scan Configured Account IDs (Batch)
[3] Show Blacklist Summary
[4] Scan Single Account (Paste User ID)
[5] Exit

=================================================
```

### Option 1: VRChat Group Scanner

Enter a VRChat Group ID.

The scanner retrieves the group's members and screens each account against the configured blacklists.

### Option 2: Batch Account Scanner

Scans all valid User IDs configured in `ACCOUNT_IDS_TO_SCAN`.

### Option 3: Blacklist Summary

Displays the configured group IDs, display names, User IDs, and batch scanning accounts.

### Option 4: Single Account Scanner

Allows you to paste a VRChat User ID directly into the terminal.

No source-code editing is necessary for individual scans.

### Option 5: Exit

Closes the scanner.

## Reports

Scan reports are automatically saved in the `reports` directory.

The scanner generates:

- **JSON:** Detailed scan results.
- **CSV:** Spreadsheet-compatible scan results.
- **JSONL:** Historical scan records.

Each report includes available account information, blacklist matches, visible group memberships, and scan status.

## Important Notes

- The scanner can only evaluate information returned by the VRChat API.
- Group memberships that are not returned by the API cannot be evaluated.
- A blacklist match is an indication for manual review, not proof of misconduct.
- API availability, authentication, permissions, and rate limits can affect scanning.
- Do not share authentication cookies or commit them to source control.

## Disclaimer

This project is an independent community screening utility and is not affiliated with, endorsed by, or officially supported by VRChat Inc.

Use the scanner responsibly and respect VRChat's API guidelines and terms of service.
