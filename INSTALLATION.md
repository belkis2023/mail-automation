# Windows Installation Guide

Follow these steps carefully to set up the project for the first time.

### Step 1: Create and Prepare Your Google Sheet

This is the most important step. The script relies on the exact names of the tabs and columns.

1.  Create a new Google Sheet.
2.  Rename the first tab at the bottom to **`Recipients`**.
3.  In the first row (the header), create the exact columns: **`firstName`**, **`lastName`**, **`email`**, **`sent?`**, **`timestamp`**. These are case-sensitive.
4.  Create a second tab at the bottom and name it **`Settings`**.
5.  Set up the `Settings` tab like this:
    - In cell A1, type `Setting`. In cell B1, type `Value`.
    - In cell A2, type `Test_Emails`. In cell B2, type a comma-separated list of emails that should receive tests (e.g., `you@example.com, manager@example.com`).
    - In cell A3, type `Test_Sample_Size`. In cell B3, type a number (e.g., `5`).
6.  Copy the **Sheet ID** from the URL. It's the long string of characters between `/d/` and `/edit`.

### Step 2: Configure Google Cloud & Credentials

1.  Log into the Google Account that owns (or has Editor access to) the Google Sheet.
2.  Go to the [Google Cloud Console](https://console.cloud.google.com/) and create a new project.
3.  **Enable APIs**: In your project, go to "APIs & Services" > "Library".
    - Search for **"Gmail API"** and click "Enable".
    - Search for **"Google Sheets API"** and click "Enable".
4.  **Configure Consent Screen**: Go to "APIs & Services" > "OAuth consent screen". Select **"External"** user type and fill in the required app name and email fields.
5.  **Create Credentials**: Go to "Credentials", click **"+ CREATE CREDENTIALS"** > **"OAuth client ID"**. Select **"Desktop app"**.
6.  **Download Credentials File**: Click **"DOWNLOAD JSON"**. Rename the downloaded file to **`credentials.json`** and place it in your project folder.

### Step 3: Configure the Python Script (Required)

1.  Open the **`send_emails.py`** file in a text editor.
2.  Find the line `SPREADSHEET_ID = 'YOUR_SPREADSHEET_ID_HERE'`.
3.  Replace `'YOUR_SPREADSHEET_ID_HERE'` with the actual ID of your Google Sheet you copied in Step 1.
4.  Save the file.

### Step 4: Install Dependencies & Authorize

1.  Double-click the **`install.bat`** file. A black window will appear and install the required libraries. Wait for it to finish, then press any key to close it.
2.  Double-click the **`run.bat`** file for the first time. Your web browser will open and ask you to log in and grant permission for the script to access your Gmail and Google Sheets.
3.  You may see a warning "Google hasn’t verified this app". This is normal for your own scripts. Click "Advanced", then "Go to [Your App Name] (unsafe)".
4.  Grant the requested permissions. A `token.json` file will be created in your folder.

**Setup is now complete!** For all future sends, you will only need to double-click `run.bat`.