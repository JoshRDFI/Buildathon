"""Gmail integration module - COMMENTED OUT for demo mode.

This module contains the Gmail API integration code that can be enabled
for production use by uncommenting the code and setting up OAuth2 credentials.
"""

# NOTE: All Gmail integration code is commented out for demo mode
# Uncomment the following imports and code when ready to connect to real Gmail

# import os
# import pickle
# from typing import List, Dict, Any, Optional
# from datetime import datetime
# 
# from google.auth.transport.requests import Request
# from google.oauth2.credentials import Credentials
# from google_auth_oauthlib.flow import InstalledAppFlow
# from googleapiclient.discovery import build
# from googleapiclient.errors import HttpError
# 
# from .settings import settings

import logging

logger = logging.getLogger(__name__)


class GmailClient:
    """Gmail API client - READY TO ENABLE for production."""
    
    def __init__(self):
        """Initialize Gmail client (currently disabled for demo)."""
        self.service = None
        self.credentials = None
        
        if settings.DEMO_MODE:
            print("📧 Gmail Client: DEMO MODE - Gmail integration disabled")
            print("💡 To enable Gmail integration:")
            print("   1. Set DEMO_MODE=false in .env")
            print("   2. Add Gmail OAuth2 credentials to .env")
            print("   3. Uncomment Gmail API imports in gmail_integration.py")
            return
        
        # Production Gmail initialization would go here
        # self._authenticate()
    
    # COMMENTED OUT - Ready to enable for production
    # 
    # def _authenticate(self):
    #     """Authenticate with Gmail API using OAuth2."""
    #     SCOPES = [
    #         'https://www.googleapis.com/auth/gmail.readonly',
    #         'https://www.googleapis.com/auth/gmail.modify'
    #     ]
    #     
    #     creds = None
    #     # Load existing credentials
    #     if os.path.exists('token.pickle'):
    #         with open('token.pickle', 'rb') as token:
    #             creds = pickle.load(token)
    #     
    #     # If there are no (valid) credentials available, let the user log in
    #     if not creds or not creds.valid:
    #         if creds and creds.expired and creds.refresh_token:
    #             creds.refresh(Request())
    #         else:
    #             # Create OAuth2 flow
    #             flow = InstalledAppFlow.from_client_config(
    #                 {
    #                     "installed": {
    #                         "client_id": settings.GMAIL_CLIENT_ID,
    #                         "client_secret": settings.GMAIL_CLIENT_SECRET,
    #                         "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    #                         "token_uri": "https://oauth2.googleapis.com/token",
    #                         "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
    #                     }
    #                 }, 
    #                 SCOPES
    #             )
    #             creds = flow.run_local_server(port=0)
    #         
    #         # Save credentials for next run
    #         with open('token.pickle', 'wb') as token:
    #             pickle.dump(creds, token)
    #     
    #     self.credentials = creds
    #     self.service = build('gmail', 'v1', credentials=creds)
    #     logger.info("Gmail API authentication successful")
    # 
    # def get_recent_emails(self, max_results: int = 200) -> List[Dict[str, Any]]:
    #     """Fetch recent emails from Gmail."""
    #     if not self.service:
    #         logger.error("Gmail service not initialized")
    #         return []
    #     
    #     try:
    #         # Get message IDs
    #         results = self.service.users().messages().list(
    #             userId='me',
    #             maxResults=max_results,
    #             q='in:inbox'  # Only inbox emails
    #         ).execute()
    #         
    #         messages = results.get('messages', [])
    #         logger.info(f"Found {len(messages)} messages")
    #         
    #         # Fetch full message details
    #         emails = []
    #         for message in messages:
    #             try:
    #                 msg = self.service.users().messages().get(
    #                     userId='me',
    #                     id=message['id'],
    #                     format='full'
    #                 ).execute()
    #                 
    #                 email_data = self._parse_email_message(msg)
    #                 if email_data:
    #                     emails.append(email_data)
    #                     
    #             except HttpError as e:
    #                 logger.warning(f"Failed to fetch message {message['id']}: {e}")
    #                 continue
    #         
    #         logger.info(f"Successfully parsed {len(emails)} emails")
    #         return emails
    #         
    #     except HttpError as error:
    #         logger.error(f"Gmail API error: {error}")
    #         return []
    # 
    # def _parse_email_message(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    #     """Parse a Gmail message into our email format."""
    #     try:
    #         payload = message.get('payload', {})
    #         headers = payload.get('headers', [])
    #         
    #         # Extract headers
    #         subject = ""
    #         sender = ""
    #         date = ""
    #         
    #         for header in headers:
    #             name = header.get('name', '').lower()
    #             value = header.get('value', '')
    #             
    #             if name == 'subject':
    #                 subject = value
    #             elif name == 'from':
    #                 sender = value
    #             elif name == 'date':
    #                 date = value
    #         
    #         # Extract body
    #         body = self._extract_email_body(payload)
    #         
    #         # Parse timestamp
    #         internal_date = message.get('internalDate')
    #         if internal_date:
    #             timestamp = datetime.fromtimestamp(int(internal_date) / 1000)
    #         else:
    #             timestamp = datetime.now()
    #         
    #         # Determine if read
    #         label_ids = message.get('labelIds', [])
    #         is_read = 'UNREAD' not in label_ids
    #         
    #         return {
    #             "id": message.get('id'),
    #             "sender": sender,
    #             "subject": subject,
    #             "body": body,
    #             "timestamp": timestamp,
    #             "is_read": is_read,
    #             "is_archived": False,
    #             "priority": "normal",  # Gmail doesn't have built-in priority
    #             "gmail_thread_id": message.get('threadId'),
    #             "gmail_labels": label_ids
    #         }
    #         
    #     except Exception as e:
    #         logger.error(f"Failed to parse email message: {e}")
    #         return None
    # 
    # def _extract_email_body(self, payload: Dict[str, Any]) -> str:
    #     """Extract email body from Gmail message payload."""
    #     body = ""
    #     
    #     # Check if message has parts
    #     if 'parts' in payload:
    #         for part in payload['parts']:
    #             if part.get('mimeType') == 'text/plain':
    #                 data = part.get('body', {}).get('data', '')
    #                 if data:
    #                     import base64
    #                     body = base64.urlsafe_b64decode(data).decode('utf-8')
    #                     break
    #     else:
    #         # Single part message
    #         if payload.get('mimeType') == 'text/plain':
    #             data = payload.get('body', {}).get('data', '')
    #             if data:
    #                 import base64
    #                 body = base64.urlsafe_b64decode(data).decode('utf-8')
    #     
    #     return body
    # 
    # def archive_email(self, email_id: str) -> bool:
    #     """Archive an email in Gmail."""
    #     if not self.service:
    #         logger.error("Gmail service not initialized")
    #         return False
    #     
    #     try:
    #         # Remove INBOX label to archive
    #         self.service.users().messages().modify(
    #             userId='me',
    #             id=email_id,
    #             body={'removeLabelIds': ['INBOX']}
    #         ).execute()
    #         
    #         logger.info(f"Successfully archived email {email_id}")
    #         return True
    #         
    #     except HttpError as error:
    #         logger.error(f"Failed to archive email {email_id}: {error}")
    #         return False
    # 
    # def archive_emails(self, email_ids: List[str]) -> int:
    #     """Archive multiple emails in Gmail."""
    #     if not self.service:
    #         logger.error("Gmail service not initialized")
    #         return 0
    #     
    #     archived_count = 0
    #     for email_id in email_ids:
    #         if self.archive_email(email_id):
    #             archived_count += 1
    #     
    #     logger.info(f"Archived {archived_count}/{len(email_ids)} emails")
    #     return archived_count


# Global Gmail client instance
gmail_client = GmailClient()