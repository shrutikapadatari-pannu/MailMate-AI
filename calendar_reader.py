
import os
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# ==========================================
# 1. GOOGLE CALENDAR CONFIGURATION
# ==========================================

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly"
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIALS_FILE = os.path.join(
    BASE_DIR,
    "credentials.json"
)

TOKEN_FILE = os.path.join(
    BASE_DIR,
    "calendar_token.json"
)


# ==========================================
# 2. CONNECT TO GOOGLE CALENDAR
# ==========================================

def get_calendar_service():

    creds = None

    # Load existing Calendar token
    if os.path.exists(TOKEN_FILE):

        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE,
            SCOPES
        )

    # Check authentication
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

        # Save Calendar token separately
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build(
        "calendar",
        "v3",
        credentials=creds
    )


# ==========================================
# 3. FETCH UPCOMING CALENDAR EVENTS
# ==========================================

def get_upcoming_events(max_results=10):

    service = get_calendar_service()

    now = datetime.now(timezone.utc).isoformat()

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=now,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime"
        )
        .execute()
    )

    events = events_result.get("items", [])

    meetings = []

    for event in events:

        start = event.get("start", {})
        end = event.get("end", {})

        meeting = {

            "id": event.get("id"),

            "summary": event.get(
                "summary",
                "Untitled Meeting"
            ),

            "start": start.get(
                "dateTime",
                start.get("date")
            ),

            "end": end.get(
                "dateTime",
                end.get("date")
            ),

            "location": event.get(
                "location",
                "Not specified"
            ),

            "description": event.get(
                "description",
                ""
            )
        }

        meetings.append(meeting)

    return meetings


# ==========================================
# 4. FORMAT MEETING DATE AND TIME
# ==========================================

def format_event_time(value):

    if not value:
        return "Not available"

    try:

        if "T" not in value:

            date_value = datetime.strptime(
                value,
                "%Y-%m-%d"
            )

            return date_value.strftime("%d %B %Y (All day)")

        date_value = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        return date_value.strftime(
            "%d %B %Y, %I:%M %p"
        )

    except ValueError:

        return value


# ==========================================
# 5. DETECT SCHEDULING CONFLICTS
# ==========================================

def detect_conflicts(meetings):

    conflicts = []

    timed_meetings = []

    # Ignore all-day events for time-overlap checking
    for meeting in meetings:

        start = meeting.get("start")
        end = meeting.get("end")

        if not start or not end:
            continue

        if "T" in str(start) and "T" in str(end):

            try:

                start_time = datetime.fromisoformat(
                    start.replace("Z", "+00:00")
                )

                end_time = datetime.fromisoformat(
                    end.replace("Z", "+00:00")
                )

                timed_meetings.append({
                    "meeting": meeting,
                    "start": start_time,
                    "end": end_time
                })

            except ValueError:
                continue

    # Sort meetings by start time
    timed_meetings.sort(
        key=lambda item: item["start"]
    )

    # Compare every meeting with the following meetings
    for i in range(len(timed_meetings)):

        for j in range(i + 1, len(timed_meetings)):

            first = timed_meetings[i]
            second = timed_meetings[j]

            # Overlap exists only when start is before end
            if second["start"] < first["end"]:

                conflicts.append({

                    "meeting_1": first["meeting"]["summary"],

                    "meeting_2": second["meeting"]["summary"],

                    "start_1": first["meeting"]["start"],

                    "end_1": first["meeting"]["end"],

                    "start_2": second["meeting"]["start"],

                    "end_2": second["meeting"]["end"]

                })

    return conflicts


# ==========================================
# 6. TEST CALENDAR CONNECTION
# ==========================================

if __name__ == "__main__":

    try:

        print("\n========== MAILMATE AI CALENDAR ==========")

        meetings = get_upcoming_events()

        print("\nGoogle Calendar connected successfully!")

        print("\nUpcoming meetings found:", len(meetings))

        if meetings:

            for meeting in meetings:

                print("\nMeeting:", meeting["summary"])

                print(
                    "Start:",
                    format_event_time(meeting["start"])
                )

                print(
                    "End:",
                    format_event_time(meeting["end"])
                )

                print(
                    "Location:",
                    meeting["location"]
                )

        else:

            print("No upcoming meetings found.")

        # Detect scheduling conflicts
        conflicts = detect_conflicts(meetings)

        print(
            "\nScheduling conflicts found:",
            len(conflicts)
        )

        if conflicts:

            for conflict in conflicts:

                print(
                    "\nConflict:",
                    conflict["meeting_1"],
                    "and",
                    conflict["meeting_2"]
                )

        else:

            print("No scheduling conflicts detected.")

    except Exception as error:

        print("\nCalendar error:")
        print(type(error).__name__, error)
