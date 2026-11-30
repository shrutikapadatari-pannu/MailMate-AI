
import os
import re
import base64
from html import unescape
from html.parser import HTMLParser

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from free_summarizer import summarize_email


# ==========================================
# 1. GMAIL CONFIGURATION
# ==========================================

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIALS_FILE = os.path.join(
    BASE_DIR, "credentials.json"
)

TOKEN_FILE = os.path.join(
    BASE_DIR, "gmail_token.json"
)


# ==========================================
# 2. HTML EMAIL PARSER
# ==========================================

class EmailHTMLParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)

    def get_text(self):
        return " ".join(self.text)


# ==========================================
# 3. DECODE EMAIL DATA
# ==========================================

def decode_email_data(data):

    try:
        decoded = base64.urlsafe_b64decode(
            data + "=" * (-len(data) % 4)
        )

        return decoded.decode(
            "utf-8",
            errors="replace"
        )

    except Exception:
        return ""


# ==========================================
# 4. CLEAN HTML CONTENT
# ==========================================

def clean_html(content):

    content = re.sub(
        r"<(style|script)\b[^>]*>.*?</\1>",
        " ",
        content,
        flags=re.I | re.S
    )

    parser = EmailHTMLParser()
    parser.feed(content)

    return unescape(
        parser.get_text()
    ).strip()


# ==========================================
# 5. GET EMAIL ATTACHMENT DATA
# ==========================================

def get_attachment_data(
    service,
    message_id,
    attachment_id
):

    try:

        attachment = (
            service.users()
            .messages()
            .attachments()
            .get(
                userId="me",
                messageId=message_id,
                id=attachment_id
            )
            .execute()
        )

        return decode_email_data(
            attachment.get("data", "")
        )

    except Exception:
        return ""


# ==========================================
# 6. EXTRACT EMAIL BODY
# ==========================================

def extract_email_body(
    service,
    message_id,
    payload
):

    plain_parts = []
    html_parts = []

    def process_part(part):

        mime_type = part.get("mimeType", "")
        filename = part.get("filename", "")

        # Ignore file attachments
        if filename:
            return

        body_info = part.get("body", {})
        data = body_info.get("data")

        # Retrieve separately stored email content
        if not data and body_info.get("attachmentId"):

            data = get_attachment_data(
                service,
                message_id,
                body_info["attachmentId"]
            )

        if data:

            content = decode_email_data(data)

            if mime_type == "text/plain" and content:
                plain_parts.append(content)

            elif mime_type == "text/html" and content:
                html_parts.append(
                    clean_html(content)
                )

        # Check nested email parts
        for child in part.get("parts", []):
            process_part(child)

    process_part(payload)

    if plain_parts:
        return "\n".join(plain_parts).strip()

    if html_parts:
        return "\n".join(html_parts).strip()

    return ""


# ==========================================
# 7. CONNECT TO GMAIL
# ==========================================

def get_gmail_service():

    creds = None

    # Load existing Gmail token
    if os.path.exists(TOKEN_FILE):

        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE,
            SCOPES
        )

    # Validate authentication
    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:

            creds.refresh(Request())

        else:

            if not os.path.exists(CREDENTIALS_FILE):

                raise FileNotFoundError(
                    "credentials.json was not found "
                    "in the project folder."
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE,
                SCOPES
            )

            creds = flow.run_local_server(port=0)

        # Save Gmail token separately
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build(
        "gmail",
        "v1",
        credentials=creds
    )


# ==========================================
# 8. READ LATEST EMAILS
# ==========================================

def read_emails():

    try:

        service = get_gmail_service()

        results = (
            service.users()
            .messages()
            .list(
                userId="me",
                maxResults=5
            )
            .execute()
        )

        messages = results.get("messages", [])

        print("\n========== MAILMATE AI ==========")
        print("Your latest 5 emails\n")

        if not messages:

            print("No emails found.")
            return

        for message in messages:

            email = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=message["id"],
                    format="full"
                )
                .execute()
            )

            headers = email.get(
                "payload", {}
            ).get("headers", [])

            # Extract sender
            sender = next(
                (
                    h["value"]
                    for h in headers
                    if h["name"].lower() == "from"
                ),
                "Unknown Sender"
            )

            # Extract subject
            subject = next(
                (
                    h["value"]
                    for h in headers
                    if h["name"].lower() == "subject"
                ),
                "No Subject"
            )

            # Extract email content
            body = extract_email_body(
                service,
                message["id"],
                email.get("payload", {})
            )

            print("\nFrom:", sender)
            print("Subject:", subject)

            if body:

                print("\nEmail Content:")
                print(body[:1000])

                print(
                    "\n---------- FREE EMAIL SUMMARY ----------"
                )

                print(summarize_email(body))

            else:

                print("\nNo readable email content found.")
                print(
                    "This email may contain an unsupported format."
                )

            print("\n" + "=" * 45)

    except Exception as error:

        print("\nAn error occurred:")
        print(type(error).__name__, error)


# ==========================================
# 9. RUN PROGRAM
# ==========================================

if __name__ == "__main__":
    read_emails()
