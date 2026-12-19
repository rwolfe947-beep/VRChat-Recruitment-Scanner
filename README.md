# VRChat Recruitment Scanner

**Version:** 1.1

## Overview

A Python-based VRChat recruitment screening tool designed to help review VRChat accounts and groups against configurable blacklists.

## Features

- Manually scan an individual VRChat account by pasting its User ID.
- Batch scan multiple accounts configured in the script.
- Scan VRChat group members.
- Check accounts against blacklisted Group IDs.
- Check accounts against blacklisted User IDs.
- Check accounts against blacklisted display names.
- Retrieve group names and account information.
- Generate JSON, CSV, and JSONL reports.

## Requirements

- Windows, Linux, or macOS.
- Python 3.10 or newer.
- A VRChat account.
- VRChat authentication cookie.
- Internet connection.

## Installation

Install the required Python package:

```powershell
py -m pip install requests
```

## Windows and OneDrive Setup

If you're using Windows and have OneDrive backing up your Desktop, you can keep the scanner in a dedicated folder there.

### 1. Create the project folder

Create a folder named:

```text
VRChatScanner
```

A recommended folder layout is:

```text
OneDrive
└── Desktop
    └── VRChatScanner
        ├── vrchat_scanner.py
        └── reports
```

The `reports` folder will be created automatically when the scanner runs if it doesn't already exist.

### 2. Open PowerShell in the folder

Open PowerShell and enter:

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\VRChatScanner"
```

This takes you directly to the scanner folder on your OneDrive Desktop.

If your OneDrive Desktop folder is located somewhere else, open the folder in File Explorer, click the address bar, type `powershell`, and press Enter.

### 3. Run the scanner

Once PowerShell is in the project folder, run:

```powershell
py vrchat_scanner.py
```

**Important:** Make sure the Python file is named `vrchat_scanner.py`, or change the command to match its actual filename.

## Configuration

Open `vrchat_scanner.py` in Visual Studio Code or another text editor.

At the top of the script, you can configure the blacklists and accounts to scan.

### Blacklisted Group IDs

Add the Group IDs you want the scanner to check for:

```python
BLACKLISTED_GROUP_IDS = [
    "GROUP_ID_HERE",
    "ANOTHER_GROUP_ID_HERE",
]
```

### Accounts to Batch Scan

Add account User IDs here:

```python
ACCOUNT_IDS_TO_SCAN = [
    "USER_ID_HERE",
]
```

### Blacklisted Display Names

```python
BLACKLISTED_DISPLAY_NAMES = [
    "ExampleName",
]
```

### Blacklisted User IDs

```python
BLACKLISTED_USER_IDS = [
    "USER_ID_HERE",
]
```

Keep commas between entries. Each ID or name should be enclosed in quotation marks.

## VRChat Authentication

The scanner requires VRChat authentication to access account and group information.

In PowerShell, set your authentication cookie:

```powershell
$env:VRCHAT_AUTH_TOKEN="YOUR_AUTH_COOKIE"
```

If your account uses two-factor authentication, you may also need:

```powershell
$env:VRCHAT_2FA_COOKIE="YOUR_2FA_COOKIE"
```

These environment variables apply to the current PowerShell window. If you close it, you may need to set them again.

**Never share your authentication cookies or upload them publicly.**

## Scanner Menu

The scanner provides the following options:

1. **Group Scanner** — Scan members of a specified VRChat group.
2. **Batch Account Scanner** — Scan the accounts listed in the script.
3. **Blacklist Summary** — Display the configured blacklist entries.
4. **Single Account Scanner** — Paste a VRChat User ID and scan that account.
5. **Exit** — Close the scanner.

## Reports

Scan results are saved in the `reports` folder.

Supported formats:

- `.json` — Structured scan results.
- `.csv` — Spreadsheet-compatible results.
- `.jsonl` — Line-by-line scan history.

You can open CSV reports with Excel.

## Important Notes

- The scanner can only check information made available through the VRChat API.
- Hidden or inaccessible group memberships may not appear in scan results.
- A blacklist match should be reviewed manually before making recruitment decisions.
- API errors, authentication problems, permissions, and rate limits can affect scan results.
- Keep authentication cookies private.
- Do not upload authentication credentials to GitHub or other public repositories.

## Disclaimer

This is an independent community-made tool and is not affiliated with, endorsed by, or supported by VRChat Inc.
