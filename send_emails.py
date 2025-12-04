# --- Standard Library Imports ---
# These modules are built into Python and are used for various tasks.
import os           # Used to check for the existence of files like 'token.json'.
import base64       # Used to encode the email message into a format the Gmail API accepts.
import time         # Used to create delays between sending emails (time.sleep).
from datetime import datetime # Used to get the current date and time for timestamps.

# --- Email-related Imports ---
# These modules help construct a proper email with different parts (HTML, images).
from email.mime.multipart import MIMEMultipart # The main container for an email with multiple parts.
from email.mime.text import MIMEText           # Used to create the text/HTML part of the email.
from email.mime.image import MIMEImage         # Used to attach images to the email.

# --- Google API Library Imports ---
# These are from the libraries we installed and handle all communication with Google.
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# --- GLOBAL CONFIGURATION ---
# This is the only line of code a user needs to change.
# It tells the script which Google Sheet to use.
SPREADSHEET_ID = '1BvUdIPLLFQK0aKTTCygPMIV9JrigR8_z4kl-qQrT8ac'

# --- MODIFIED: Added a variable for the Old Members sheet name ---
OLD_MEMBERS_SHEET_NAME = 'Old Members'

# These are the "permissions" our script will ask the user to grant.
SCOPES = [
    'https://www.googleapis.com/auth/gmail.send', 
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/gmail.readonly' # Needed to get the user's profile/email address.
]

# These settings control the sending speed to avoid being flagged as spam.
DELAY_PER_EMAIL = 2  # Seconds to wait between each email.
BATCH_SIZE = 50      # Number of emails to send before taking a longer pause.
DELAY_PER_BATCH = 30 # Seconds to wait between batches.
# --- END CONFIGURATION ---


def authenticate():
    """
    Handles user authentication with Google's OAuth 2.0 system.
    """
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
            
    return creds

def get_settings(service):
    """
    Fetches settings from the 'Settings' tab in a dynamic way.
    """
    
    print("[INFO] Fetching script settings from the 'Settings' tab...")
    try:
        result = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range='Settings').execute()
        values = result.get('values', [])
        
        if not values or len(values) < 2:
            print("[ERROR] CRITICAL: The 'Settings' tab is empty or missing data rows.")
            return None

        headers = values[0]
        data_rows = values[1:]
        
        if 'Setting' not in headers or 'Value' not in headers:
            print("[ERROR] CRITICAL: 'Settings' tab must have columns named 'Setting' and 'Value'.")
            return None

        setting_col_index = headers.index('Setting')
        value_col_index = headers.index('Value')

        settings = {}
        for row in data_rows:
            if row and len(row) > max(setting_col_index, value_col_index):
                key = row[setting_col_index].strip()
                value = row[value_col_index].strip()
                if key:
                    settings[key] = value

        required_settings = ['Test_Emails', 'Test_Sample_Size', 'Sender_Name']
        for setting in required_settings:
            if setting not in settings or not settings[setting]:
                print(f"[ERROR] CRITICAL: Setting '{setting}' not found or is empty in the 'Settings' tab.")
                return None

        print("[INFO] Settings loaded successfully.")
        return settings
    except HttpError as error:
        print(f"[ERROR] Could not load settings from the sheet: {error}")
        return None

def get_recipients_data(service):
    """Fetches all data from the 'Recipients' tab."""
    
    print("[INFO] Fetching data from 'Recipients' tab...")
    try:
        result = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range='Recipients').execute()
        values = result.get('values', [])
        if not values:
            print("[ERROR] The 'Recipients' tab is empty.")
            return None, None
            
        # This line now loops through each header and removes any accidental whitespace.
        headers = [header.strip() for header in values[0]]
        contacts_data = values[1:]
        print(f"[INFO] Found {len(headers)} columns and {len(contacts_data)} contacts.")
        return headers, contacts_data
    except HttpError as error:
        print(f"[ERROR] An API error occurred while reading the 'Recipients' tab: {error}")
        return None, None
    

def validate_headers(headers):
    """Checks if all required headers are present in the 'Recipients' tab."""
    
    required_headers = ['firstName', 'lastName', 'email', 'sent?', 'timestamp', 'isFree']
    print("[INFO] Validating headers...")
   
    for header in required_headers:
        if header not in headers:
            print(f"[ERROR] CRITICAL: Required header '{header}' not found in the 'Recipients' tab.")
            return False
    print("[INFO] Headers are valid.")
    return True

# --- NEW: Helper function to read and validate data from the Old Members sheet ---
def get_old_members_data(service):
    """Fetches headers and data from the 'Old Members' tab."""
    print(f"[INFO] Fetching data from '{OLD_MEMBERS_SHEET_NAME}' tab...")
    try:
        result = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range=OLD_MEMBERS_SHEET_NAME).execute()
        values = result.get('values', [])
        if not values or len(values) < 2:
            print(f"[INFO] '{OLD_MEMBERS_SHEET_NAME}' tab is empty or has no data rows.")
            return [], []
        
        headers = [h.strip() for h in values[0]]
        data = values[1:]
        
        # Validates the headers based on your provided list.
        required_old_headers = ['Firstname', 'Lastname', 'Adresse e-mail', 'sent?', 'timestamp']
        for header in required_old_headers:
            if header not in headers:
                print(f"[ERROR] CRITICAL: '{OLD_MEMBERS_SHEET_NAME}' tab must have a '{header}' column.")
                return [], []
        
        print(f"[INFO] Found {len(data)} total records in '{OLD_MEMBERS_SHEET_NAME}'.")
        return headers, data
        
    except HttpError as error:
        print(f"[ERROR] An API error occurred while reading the '{OLD_MEMBERS_SHEET_NAME}' tab: {error}")
        return [], []


def main():
    """The main function that orchestrates the entire process."""
    print("--- Starting Email Automation Script ---")
    creds = authenticate()
    
    try:
        service = build('sheets', 'v4', credentials=creds)
        gmail_service = build('gmail', 'v1', credentials=creds)
        
        settings = get_settings(service)
        if not settings: return

        # --- MODIFIED: Data Loading is now the first step ---
        recipients_headers, all_recipients_rows = get_recipients_data(service)
        if not recipients_headers or not validate_headers(recipients_headers): return

        old_members_headers, all_old_members_rows = get_old_members_data(service)

        sender_name = settings['Sender_Name']
        profile = gmail_service.users().getProfile(userId='me').execute()
        user_email_address = profile['emailAddress']
        print(f"[INFO] Script will send emails from: \"{sender_name}\" <{user_email_address}>")

        is_live_mode = input("--> Do you want to run in LIVE mode? (This will send to real users and update the sheet) (yes/no): ").lower() == 'yes'

        if not is_live_mode:
            print("\n[INFO] RUNNING IN TEST MODE. The Google Sheet will NOT be updated.")
            test_email_list = [email.strip() for email in settings['Test_Emails'].split(',')]
            test_sample_size = int(settings['Test_Sample_Size'])
            print(f"       -> Test emails will be sent to: {', '.join(test_email_list)}")
            print(f"       -> Sample size for each phase will be up to: {test_sample_size}")
        else:
            print("\n[INFO] RUNNING IN LIVE MODE. The Google Sheet WILL be updated.")
        
        try:
            with open('images/acm-insat.png', 'rb') as f:
                signature_image_data = f.read()
        except FileNotFoundError:
            print("[ERROR] CRITICAL: Could not find 'images/acm-insat.png'. Please check the file path.")
            return

        # --- Master tracking variables for both phases ---
        sheet_updates_data = []
        processed_emails_this_run = set()
        sent_count = 0

        # =================================================================================
        # --- NEW: PHASE 1 - PROCESS OLD MEMBERS (SEND RENEWAL EMAILS) ---
        # =================================================================================
        print("\n--- PHASE 1: PROCESSING OLD MEMBERS ---")
        
        if old_members_headers:
            # Get column indexes using the exact headers you provided.
            old_email_col = old_members_headers.index('Adresse e-mail')
            old_sent_col = old_members_headers.index('sent?')
            old_fname_col = old_members_headers.index('Firstname')
            old_lname_col = old_members_headers.index('Lastname')
            old_timestamp_col = old_members_headers.index('timestamp')

            # Filter for old members who need a renewal email
            old_members_to_email = [
                {'data': row, 'row_index': i + 2}
                for i, row in enumerate(all_old_members_rows)
                if len(row) > old_sent_col and row[old_sent_col] in ['0', ''] # Handles 0 or blank
            ]
            print(f"Found {len(old_members_to_email)} old members who need a renewal email.")

            if is_live_mode:
                old_members_to_process = old_members_to_email
            else: # Test Mode
                old_members_to_process = old_members_to_email[:test_sample_size]

            for member in old_members_to_process:
                row_data = member['data']
                member_email = row_data[old_email_col]
                first_name = row_data[old_fname_col].title()
                last_name = row_data[old_lname_col].title()

                if member_email in processed_emails_this_run: continue

                try:
                    # Create a simple, text-based renewal email.
                    msg = MIMEMultipart('related')
                    msg['From'] = f'"{sender_name}" <{user_email_address}>'
                    
                    # ---  ---
                    renew_email_html = f"""
                    <!DOCTYPE html><html><head><meta charset="UTF-8"></head><body style="font-family: Arial, sans-serif; font-size: 16px; color: #333; line-height: 1.6; margin: 0; padding: 20px;">
                    <div style="max-width: 650px; margin: auto; border: 1px solid #ddd; padding: 20px; border-radius: 8px;">
                        <h1 style="font-size: 24px; color: #1a1a1a;">Friendly Reminder: Renew Your ACM Membership</h1>
                        <p>Hello {first_name} {last_name},</p>
                        <p>We hope this message finds you well! This is a friendly reminder for our senior members who have not yet renewed their membership.</p>
                        <p><strong>You can make your payment of the membership fee, which is 30 DT, at any time without needing to fill out the form.</strong> Our committee members will be available to assist you from Monday to Friday, between 13:00 and 14:00.</p>
                        <p>You can also reach out to us to arrange the payment:</p>
                        <ul style="list-style-type: disc; padding-left: 20px;">
                            <li>Adem Saidi - Treasurer – <strong>94 847 143</strong></li>
                            <li>Mariem El Fouzi - President – <strong>99 024 421</strong></li>
                            <li>Ahmed Saad - Vice President – <strong>28 166 479</strong></li>
                            <li>Belkis Ghedir - HR Manager – <strong>21 685 739</strong></li>
                        </ul>
                        <p>If you have any questions or need further details, feel free to contact us.</p>
                        <p>Best regards.</p>
                        <img src="cid:image1" alt="ACM Club Signature" style="width: 100%; max-width: 650px; height: auto; margin-top: 20px;">
                    </div></body></html>
                    """
                    msg.attach(MIMEText(renew_email_html, 'html'))

                    img = MIMEImage(signature_image_data)
                    img.add_header('Content-ID', '<image1>')
                    img.add_header('Content-Disposition', 'attachment', filename='signature.png')
                    msg.attach(img)
                    
                    if is_live_mode:
                        msg['To'] = member_email
                        msg['Subject'] = "Friendly Reminder: Membership Fee Payment Details"
                        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
                        gmail_service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
                        print(f"[RENEWAL] [SUCCESS] Sent renewal email to: {member_email}")

                        timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        status_col_letter = chr(ord('A') + old_sent_col)
                        timestamp_col_letter = chr(ord('A') + old_timestamp_col)
                        
                        sheet_updates_data.append({'range': f"'{OLD_MEMBERS_SHEET_NAME}'!{status_col_letter}{member['row_index']}", 'values': [['1']]})
                        sheet_updates_data.append({'range': f"'{OLD_MEMBERS_SHEET_NAME}'!{timestamp_col_letter}{member['row_index']}", 'values': [[timestamp_str]]})
                    else: # Test Mode
                        msg['Subject'] = "[TEST] Friendly Reminder: Membership Fee Payment Details"
                        all_test_recipients_str = ", ".join(test_email_list)
                        msg['To'] = all_test_recipients_str
                        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
                        gmail_service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
                        print(f"[RENEWAL] [TEST] Sent ONE renewal sample for '{member_email}' to all test addresses.")
                    
                    processed_emails_this_run.add(member_email)
                    sent_count += 1
                    time.sleep(DELAY_PER_EMAIL)
                except HttpError as error:
                    print(f"[RENEWAL] [ERROR] Failed to send for {member_email}. Error: {error}")
        
        # =================================================================================
        # --- MODIFIED: PHASE 2 - PROCESS THIS YEAR'S RECIPIENTS (WELCOME EMAILS) ---
        # =================================================================================
        print("\n--- PHASE 2: PROCESSING THIS YEAR'S NEW REGISTRATIONS ---")
        
        # This section is your original logic, now with the crucial "skip" check added.
        fname_col_index = recipients_headers.index('firstName')
        lname_col_index = recipients_headers.index('lastName')
        email_col_index = recipients_headers.index('email')
        status_col_index = recipients_headers.index('sent?')
        timestamp_col_index = recipients_headers.index('timestamp')
        is_free_col_index = recipients_headers.index('isFree')
        
        contacts_to_email = [
            {'data': row, 'row_index': i + 2} 
            for i, row in enumerate(all_recipients_rows)
            if len(row) > status_col_index and row[status_col_index] in ['0', '']
        ]
        print(f"Found {len(contacts_to_email)} new registrations to process.")

        # Determine contacts to process for test mode before the loop
        if is_live_mode:
            contacts_to_process = contacts_to_email
        else:
            contacts_to_process = contacts_to_email[:test_sample_size]

        for contact in contacts_to_process:
            row_data = contact['data']
            current_row_index = contact['row_index']
            original_recipient = row_data[email_col_index]

            # --- NEW: CRUCIAL CHECK - Skip if we already sent a renewal email ---
            if original_recipient in processed_emails_this_run:
                print(f"    -> [SKIPPING] Old member '{original_recipient}' (Row {current_row_index}) already received a renewal email. Marking as processed.")
                if is_live_mode:
                    status_col_letter = chr(ord('A') + status_col_index)
                    sheet_updates_data.append({'range': f"'Recipients'!{status_col_letter}{current_row_index}", 'values': [['1']]})
                continue # Move to the next person

            # Your existing logic for creating and sending welcome emails is preserved below.
            try:
                msg = MIMEMultipart('related')
                msg['From'] = f'"{sender_name}" <{user_email_address}>'
                first_name = row_data[fname_col_index].title()
                last_name = row_data[lname_col_index].title()
                
                is_free_status = ''
                if len(row_data) > is_free_col_index:
                    is_free_status = row_data[is_free_col_index]

                html_body = ""
                if is_free_status == '1':
                    print(f"    -> Generating FREE welcome email for {first_name} {last_name}.")
                    html_body = f"""
                    <!DOCTYPE html><html><head><meta charset="UTF-8"></head><body style="font-family: Arial, sans-serif; font-size: 16px; color: #333; line-height: 1.6; margin: 0; padding: 20px;">
                    <div style="max-width: 650px; margin: auto; border: 1px solid #ddd; padding: 20px; border-radius: 8px;">
                        <h1 style="font-size: 24px; color: #1a1a1a;">Welcome to ACM Club! Your Membership is Confirmed!</h1>
                        <p>Hi {first_name} {last_name},</p>
                        <p>Congratulations and welcome to the ACM team! We're thrilled to confirm that you have been granted a <strong>free membership</strong> for this term. Your registration is complete!</p>
                        <p>You now have full access to all our exclusive member perks, including special workshops and discounts on events. We're excited to have you join our community.</p>
                        <p>To stay up-to-date with our very latest news and be the first to know about our upcoming workshops, make sure to follow us on our social media channels! Visit our <a href="https://www.facebook.com/insatacm" style="color: #007bff; text-decoration: none;">Facebook page</a> and our <a href="https://www.instagram.com/acm_insat_sc/" style="color: #007bff; text-decoration: none;">Instagram profile</a>.</p>
                        <p>Thank you once again for choosing ACM!</p>
                        <p>Best regards.</p>
                        <img src="cid:image1" alt="ACM Club Signature" style="width: 100%; max-width: 650px; height: auto; margin-top: 20px;">
                    </div></body></html>
                    """
                else:
                    #standard welcome email
                    print(f"    -> Generating STANDARD welcome email for {first_name} {last_name}.")
                    html_body = f"""
                    <!DOCTYPE html><html><head><meta charset="UTF-8"></head><body style="font-family: Arial, sans-serif; font-size: 16px; color: #333; line-height: 1.6; margin: 0; padding: 20px;">
                    <div style="max-width: 650px; margin: auto; border: 1px solid #ddd; padding: 20px; border-radius: 8px;">
                        <h1 style="font-size: 24px; color: #1a1a1a;">Welcome to ACM Club! Membership Confirmation and Payment Instructions</h1>
                        <p>Hi {first_name} {last_name},</p>
                        <p>We hope this email finds you well. On behalf of the ACM team, we're thrilled to welcome you to our club! We're excited to have you join our community.</p>
                        <p>To complete your membership registration, please proceed with <strong>the payment of the membership fee, which is 30 DT.</strong> This step is essential to confirm your membership and grant you access to exclusive perks, such as workshops and discounts on our events.</p>
                        <p>You can make your payment at our club premises on the second floor, in front of "SL." Our committee members will be available to assist you from Monday to Friday, between 13:00 and 14:00.</p>
                        <p>You can also reach out to the following people to arrange the payment:</p>
                        <ul style="list-style-type: disc; padding-left: 20px;">
                            <li>Adem Saidi - Treasurer – <strong>94 847 143</strong></li>
                            <li>Mariem El Fouzi - President – <strong>99 024 421</strong></li>
                            <li>Ahmed Saad - Vice President – <strong>28 166 479</strong></li>
                            <li>Belkis Ghedir - HR Manager – <strong>21 685 739</strong></li>
                        </ul>
                        <p>To stay up-to-date with our very latest news and be the first to know about our upcoming workshops, make sure to follow us on our social media channels! Visit our <a href="https://www.facebook.com/insatacm" style="color: #007bff; text-decoration: none;">Facebook page</a> and our <a href="https://www.instagram.com/acm_insat_sc/" style="color: #007bff; text-decoration: none;">Instagram profile</a>.</p>
                        <p>Should you have any questions or need more information, feel free to reach out to any member of our team. We're here to support you throughout your journey with ACM.</p>
                        <p>Thank you once again for choosing ACM, and we look forward to seeing you soon!</p>
                        <p>Best regards.</p>
                        <img src="cid:image1" alt="ACM Club Signature" style="width: 100%; max-width: 650px; height: auto; margin-top: 20px;">
                    </div></body></html>
                    """
                
                msg.attach(MIMEText(html_body, 'html'))
                img = MIMEImage(signature_image_data)
                img.add_header('Content-ID', '<image1>')
                img.add_header('Content-Disposition', 'attachment', filename='signature.png')
                msg.attach(img)
                
                if is_live_mode:
                    msg['To'] = original_recipient
                    msg['Subject'] = "Welcome to ACM Club! Membership Confirmation"
                    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
                    gmail_service.users().messages().send(userId="me", body={'raw': raw_message}).execute()
                    
                    print(f"[WELCOME] [SUCCESS] Email sent to {original_recipient} (Row {current_row_index}).")
                    
                    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    status_col_letter = chr(ord('A') + status_col_index)
                    timestamp_col_letter = chr(ord('A') + timestamp_col_index)
                    
                    sheet_updates_data.append({'range': f"'Recipients'!{status_col_letter}{current_row_index}", 'values': [['1']]})
                    sheet_updates_data.append({'range': f"'Recipients'!{timestamp_col_letter}{current_row_index}", 'values': [[timestamp_str]]})
                else: # Test Mode
                    msg['Subject'] = "[TEST] Welcome to ACM Club! Membership Confirmation"
                    all_test_recipients_str = ", ".join(test_email_list)
                    msg['To'] = all_test_recipients_str
                    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
                    gmail_service.users().messages().send(userId="me", body={'raw': raw_message}).execute()
                    print(f"[WELCOME] [TEST] Sent ONE welcome sample for '{original_recipient}' to all test addresses.")
                
                processed_emails_this_run.add(original_recipient) # Add to set to handle duplicates within the new list
                sent_count += 1
            except HttpError as error:
                print(f"[WELCOME] [ERROR] Failed to send for {original_recipient}. Error: {error}")

            time.sleep(DELAY_PER_EMAIL)
            if is_live_mode and (sent_count) % BATCH_SIZE == 0 and sent_count < (len(old_members_to_email) + len(contacts_to_email)):
                print(f"\n[INFO] Completed a batch. Pausing for {DELAY_PER_BATCH} seconds...")
                time.sleep(DELAY_PER_BATCH)
                print("[INFO] Resuming...\n")

        # --- FINAL BATCH UPDATE (FOR BOTH SHEETS) ---
        if is_live_mode and sheet_updates_data:
            print("\n[INFO] Applying all status updates to both sheets in a single batch...")
            body = {'valueInputOption': 'RAW', 'data': sheet_updates_data}
            service.spreadsheets().values().batchUpdate(spreadsheetId=SPREADSHEET_ID, body=body).execute()
            print("[INFO] Sheet updated successfully.")

        print(f"\n--- Run Complete ---")
        print(f"Summary: Processed a total of {sent_count} emails.")

    except Exception as e:
        print(f"\n[CRITICAL ERROR] A fatal error occurred: {e}")

if __name__ == '__main__':
    main()