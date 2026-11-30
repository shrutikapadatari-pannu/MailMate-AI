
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

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class EmailHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)

    def get_text(self):
        return " ".join(self.text)


def decode_email_data(data):
    try:
        decoded = base64.urlsafe_b64decode(
            data + "=" * (-len(data) % 4)
        )
        return decoded.decode("utf-8", errors="replace")
    except Exception:
        return ""


def clean_html(content):
    content = re.sub(
        r"<(style|script)\b[^>]*>.*?</\1>",
        " ",
        content,
        flags=re.I | re.S
    )

    parser = EmailHTMLParser()
    parser.feed(content)

    return unescape(parser.get_text()).strip()


def get_attachment_data(service, message_id, attachment_id):
    try:
        attachment = service.users().messages().attachments().get(
            userId="me",
            messageId=message_id,
            id=attachment_id
        ).execute()

        return decode_email_data(attachment.get("data", ""))
    except Exception:
        return ""


def extract_email_body(service, message_id, payload):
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

        # Retrieve body stored as a separate Gmail attachment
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
                html_parts.append(clean_html(content))

        # Check nested email parts
        for child in part.get("parts", []):
            process_part(child)

    process_part(payload)

    if plain_parts:
        return "\n".join(plain_parts).strip()

    if html_parts:
        return "\n".join(html_parts).strip()

    return ""


def get_gmail_service():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file(
            "token.json", SCOPES
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def read_emails():
    try:
        service = get_gmail_service()

        results = service.users().messages().list(
            userId="me",
            maxResults=5
        ).execute()

        messages = results.get("messages", [])

        print("\n========== MAILMATE AI ==========")
        print("Your latest 5 emails\n")

        if not messages:
            print("No emails found.")
            return

        for message in messages:
            email = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full"
            ).execute()

            headers = email.get("payload", {}).get("headers", [])

            sender = next(
                (
                    h["value"] for h in headers
                    if h["name"].lower() == "from"
                ),
                "Unknown Sender"
            )

            subject = next(
                (
                    h["value"] for h in headers
                    if h["name"].lower() == "subject"
                ),
                "No Subject"
            )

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

                print("\n---------- FREE EMAIL SUMMARY ----------")
                print(summarize_email(body))
            else:
                print("\nNo readable email content found.")
                print("This email may contain an unsupported format.")

            print("\n" + "=" * 45)

    except Exception as error:
        print("\nAn error occurred:")
        print(type(error).__name__, error)


if __name__ == "__main__":
    read_emails()
