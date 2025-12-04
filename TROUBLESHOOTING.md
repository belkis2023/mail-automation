# Troubleshooting Guide

### Error: "CRITICAL: Required header 'timestamp' not found" (or other header)

- **Problem**: Your `Recipients` tab is missing a required column, or it is misspelled/has the wrong case.
- **Solution**: Open your Google Sheet. Ensure the first row of your `Recipients` tab contains the exact, case-sensitive headers: `firstName`, `lastName`, `email`, `sent?`, `timestamp`.

### Error: "CRITICAL: 'Test_Emails' not found in the 'Settings' tab"

- **Problem**: Your `Settings` tab is missing a required setting or it is misspelled.
- **Solution**: Ensure your `Settings` tab has `Test_Emails` in cell A2 and `Test_Sample_Size` in cell A3. The header row must also contain `Setting` and `Value`.

### The script crashes, and the `token.json` file seems to be the problem.

- **Problem**: The `token.json` file might be corrupted or its permissions might have expired (e.g., if you changed your Google password or previously only authorized Gmail).
- **Solution**: **Delete the `token.json` file** and run the script again by double-clicking `run.bat`. This will force the re-authorization process, and a new, valid `token.json` will be created.

### I ran the script, but my Google Sheet wasn't updated.

- **Problem**: You likely ran the script in its default Test Mode.
- **Solution**: This is the intended safe behavior! Test Mode is a "dry run" to let you check the emails without changing your data. If the test samples you received in your inbox look correct, run the script again and type `yes` when asked if you want to run in Live Mode.