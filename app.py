
import os
import re
import html
from email.header import decode_header, make_header
from io import BytesIO

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)

from gmail_reader import get_gmail_service, extract_email_body
from calendar_reader import (
    get_upcoming_events,
    format_event_time,
    detect_conflicts,
)
from demo_data import DEMO_EMAILS, DEMO_MEETINGS
from agent_trace import save_analysis_trace


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

st.set_page_config(
    page_title="MailMate AI",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_KEY = os.getenv("GEMINI_API_KEY")
client = None

if API_KEY:
    try:
        client = genai.Client(
            api_key=API_KEY,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )
    except Exception:
        client = None


# ---------------------------------------------------------
# EMAIL ANALYSIS MODEL
# ---------------------------------------------------------

class EmailAnalysis(BaseModel):
    summary: str = Field(description="A concise summary of the email")
    category: str = Field(description="Email category")
    important: str = Field(description="Yes or No")
    priority: str = Field(description="High, Medium, or Low")
    reason: str = Field(description="Why this priority was selected")
    tasks: list[str] = Field(default_factory=list)
    deadlines: list[str] = Field(default_factory=list)
    suggested_action: str = Field(description="Recommended next action")
    reply_draft: str = Field(description="A polite suggested reply")


# ---------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------

DEFAULTS = {
    "emails": [],
    "meetings": [],
    "email_to_analyze": "",
    "last_analysis": None,
    "last_analysis_mode": "",
    "last_trace": None,
    "gmail_error": "",
    "calendar_error": "",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------------------------------------------
# TEXT HELPERS
# ---------------------------------------------------------

def decode_text(value):
    if not value:
        return ""

    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def clean_email_text(value):
    value = html.unescape(value or "")

    value = re.sub(
        r"<(script|style).*?>.*?</\1>",
        " ",
        value,
        flags=re.I | re.S,
    )

    value = re.sub(
        r"<br\s*/?>|</p>|</div>",
        "\n",
        value,
        flags=re.I,
    )

    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n\s*\n\s*\n+", "\n\n", value)

    return value.strip()


# ---------------------------------------------------------
# RULE-BASED EMAIL ANALYSIS
# ---------------------------------------------------------

def demo_analysis(email_text):

    text = (email_text or "").lower()

    high_terms = [
        "urgent",
        "immediately",
        "asap",
        "deadline",
        "due today",
        "payment",
        "action required",
        "by tomorrow",
        "tomorrow at",
        "project report",
        "submit your project",
        "final submission",
    ]

    medium_terms = [
        "meeting",
        "tomorrow",
        "submit",
        "application",
        "interview",
        "project",
    ]

    high = any(term in text for term in high_terms)
    medium = any(term in text for term in medium_terms)

    priority = (
        "High" if high
        else "Medium" if medium
        else "Low"
    )

    tasks = []

    for line in (email_text or "").splitlines():
        if re.search(
            r"\b(please|submit|complete|send|attend|review|prepare|respond)\b",
            line,
            re.I,
        ):
            tasks.append(line.strip()[:180])

    deadlines = re.findall(
        r"\b(?:today|tomorrow|by\s+[A-Za-z]+(?:\s+\d{1,2})?|\d{1,2}[/-]\d{1,2}[/-]?\d{0,4})\b",
        email_text or "",
        flags=re.I,
    )

    return EmailAnalysis(
        summary=(
            (email_text or "No email text provided")
            .strip()
            .replace("\n", " ")[:350]
        ),
        category="Work / General",
        important="Yes" if priority == "High" else "No",
        priority=priority,
        reason=(
            "Detected words or phrases that may indicate urgency."
            if priority != "Low"
            else "No strong urgency indicators were detected."
        ),
        tasks=list(dict.fromkeys(tasks))[:8],
        deadlines=list(dict.fromkeys(deadlines))[:8],
        suggested_action="Review the email and respond if action is required.",
        reply_draft=(
            "Hello,\n\n"
            "Thank you for the update. I have received your email "
            "and will review the details.\n\n"
            "Regards"
        ),
    )


# ---------------------------------------------------------
# GEMINI AI ANALYSIS
# ---------------------------------------------------------

def analyze_email(email_text):

    if client is None:
        return (
            demo_analysis(email_text),
            "Rule-based fallback (Gemini API key not configured)",
        )

    prompt = (
        "Analyze this email. Return a concise, accurate summary; "
        "category; whether it is important; priority High/Medium/Low; "
        "reason; actionable tasks; explicit deadlines; suggested action; "
        "and a polite reply draft. Do not invent deadlines or tasks.\n\n"
        "EMAIL:\n" + email_text[:18000]
    )

    try:
        result = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EmailAnalysis,
                temperature=0.2,
            ),
        )

        if result.parsed:
            return result.parsed, "Gemini AI"

        if result.text:
            return (
                EmailAnalysis.model_validate_json(result.text),
                "Gemini AI",
            )

        raise ValueError("Gemini returned an empty response.")

    except Exception as exc:
        return (
            demo_analysis(email_text),
            f"Rule-based fallback (Gemini unavailable: {str(exc)[:180]})",
        )


# ---------------------------------------------------------
# PDF REPORT
# ---------------------------------------------------------

def create_pdf(analysis):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "MailMateTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#17365D"),
    )

    story = [
        Paragraph("MailMate AI - Email Analysis Report", title_style),
        Spacer(1, 5 * mm),
        HRFlowable(width="100%", color=colors.HexColor("#4F81BD")),
        Spacer(1, 4 * mm),
    ]

    fields = [
        ("Summary", analysis.summary),
        ("Category", analysis.category),
        ("Important", analysis.important),
        ("Priority", analysis.priority),
        ("Reason", analysis.reason),
        (
            "Tasks",
            "\n".join("• " + x for x in analysis.tasks)
            or "No tasks identified",
        ),
        (
            "Deadlines",
            "\n".join("• " + x for x in analysis.deadlines)
            or "No deadlines identified",
        ),
        ("Suggested action", analysis.suggested_action),
        ("Suggested reply", analysis.reply_draft),
    ]

    for heading, value in fields:

        safe = html.escape(str(value or "")).replace("\n", "<br/>")

        story.extend([
            Paragraph(f"<b>{html.escape(heading)}</b>", styles["Heading3"]),
            Paragraph(safe, styles["BodyText"]),
            Spacer(1, 3 * mm),
        ])

    doc.build(story)

    return buffer.getvalue()


# ---------------------------------------------------------
# GMAIL FETCHING
# ---------------------------------------------------------

def fetch_latest_emails(max_results=10):

    service = get_gmail_service()

    response = service.users().messages().list(
        userId="me",
        maxResults=max_results,
    ).execute()

    messages = response.get("messages", [])
    results = []

    for item in messages:

        msg = service.users().messages().get(
            userId="me",
            id=item["id"],
            format="full",
        ).execute()

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])

        header_map = {
            h.get("name", "").lower(): h.get("value", "")
            for h in headers
        }

        subject = decode_text(
            header_map.get("subject", "(No subject)")
        )

        sender = decode_text(
            header_map.get("from", "Unknown sender")
        )

        date = decode_text(
            header_map.get("date", "")
        )

        try:
            body = extract_email_body(
                service,
                item["id"],
                payload,
            )
        except Exception:
            body = ""

        if isinstance(body, bytes):
            body = body.decode("utf-8", errors="replace")

        body = clean_email_text(str(body))

        results.append({
            "id": item["id"],
            "subject": subject,
            "from": sender,
            "date": date,
            "body": body or "(Email body could not be extracted.)",
        })

    return results


# ---------------------------------------------------------
# CALENDAR HELPERS
# ---------------------------------------------------------

def safe_event_time(value):

    try:
        return format_event_time(value)
    except Exception:
        return str(value or "Time unavailable")


def get_conflicts(meetings):

    try:
        return detect_conflicts(meetings)
    except Exception:
        return []


def format_conflict(conflict):

    if isinstance(conflict, dict):

        first = conflict.get("meeting_1", "Meeting 1")
        second = conflict.get("meeting_2", "Meeting 2")

        start1 = safe_event_time(conflict.get("start_1"))
        end1 = safe_event_time(conflict.get("end_1"))

        start2 = safe_event_time(conflict.get("start_2"))
        end2 = safe_event_time(conflict.get("end_2"))

        return (
            f"{first} ({start1} - {end1}) overlaps with "
            f"{second} ({start2} - {end2})"
        )

    return str(conflict)


# ---------------------------------------------------------
# SIDEBAR AND APPLICATION MODE
# ---------------------------------------------------------

st.sidebar.title("📧 MailMate AI")
st.sidebar.caption("Your Smart AI Email Assistant")

st.sidebar.subheader("Application Mode")

app_mode = st.sidebar.radio(
    "Choose Mode",
    ["Demo Mode", "Live Mode"],
    index=0,
)

if app_mode == "Demo Mode":

    st.sidebar.success(
        "Demo Mode active: using sample data. "
        "No Google account connection is required."
    )

    active_emails = DEMO_EMAILS
    active_meetings = DEMO_MEETINGS

else:

    st.sidebar.info(
        "Live Mode active: using your connected Google services."
    )

    active_emails = st.session_state.emails
    active_meetings = st.session_state.meetings


st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "🏠 Dashboard",
        "📨 Gmail Inbox",
        "🧠 AI Email Analyzer",
        "📅 Google Calendar",
    ],
)

st.sidebar.divider()
st.sidebar.markdown("**Connected modules**")

if app_mode == "Demo Mode":
    st.sidebar.write("📨 Gmail: Sample data")
    st.sidebar.write("📅 Calendar: Sample data")
else:
    st.sidebar.write("📨 Gmail API")
    st.sidebar.write("📅 Google Calendar API")

st.sidebar.write(
    "🧠 Gemini AI" if client else "🧠 Rule-based fallback"
)

st.title("📧 MailMate AI")

st.caption(
    "Smart Email Summarization, Priority Detection "
    "and Calendar Management"
)


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------

if page == "🏠 Dashboard":

    st.subheader("Professional Dashboard")

    st.write(
        "Manage emails, identify important messages, "
        "and keep track of meetings in one place."
    )

    if app_mode == "Demo Mode":
        st.info(
            "You are viewing sample data. "
            "Switch to Live Mode to connect your Google services."
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Emails available", len(active_emails))

    c2.metric(
        "Emails analyzed",
        1 if st.session_state.last_analysis else 0,
    )

    c3.metric("Upcoming meetings", len(active_meetings))

    c4.metric(
        "Scheduling conflicts",
        len(get_conflicts(active_meetings)),
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.markdown("### 📨 Gmail Inbox")

        if app_mode == "Demo Mode":

            st.write(
                f"{len(DEMO_EMAILS)} sample emails are available."
            )

        else:

            st.write("Fetch your latest Gmail messages.")

            if st.button(
                "Fetch Gmail messages",
                key="dash_fetch_gmail",
                use_container_width=True,
            ):

                try:
                    st.session_state.emails = fetch_latest_emails(10)
                    st.session_state.gmail_error = ""

                    st.success(
                        f"Fetched {len(st.session_state.emails)} email(s)."
                    )

                except Exception as exc:

                    st.session_state.gmail_error = str(exc)
                    st.error(f"Gmail connection failed: {exc}")

    with right:

        st.markdown("### 📅 Google Calendar")

        if app_mode == "Demo Mode":

            st.write(
                f"{len(DEMO_MEETINGS)} sample meetings are available."
            )

        else:

            st.write("Load upcoming meetings and check for conflicts.")

            if st.button(
                "Fetch calendar events",
                key="dash_fetch_calendar",
                use_container_width=True,
            ):

                try:
                    st.session_state.meetings = get_upcoming_events(
                        max_results=10
                    )

                    st.session_state.calendar_error = ""

                    st.success(
                        f"Loaded {len(st.session_state.meetings)} event(s)."
                    )

                except Exception as exc:

                    st.session_state.calendar_error = str(exc)
                    st.error(f"Calendar connection failed: {exc}")

    st.divider()

    st.info(
        "Choose a section from the left sidebar to explore MailMate AI."
    )


# ---------------------------------------------------------
# GMAIL INBOX
# ---------------------------------------------------------

elif page == "📨 Gmail Inbox":

    st.subheader("📨 Gmail Inbox")

    if app_mode == "Demo Mode":

        st.info(
            "Demo Mode: displaying sample emails. "
            "No real Gmail account is accessed."
        )

    else:

        st.write("Connect to Gmail and fetch your latest messages.")

        if st.button("🔄 Fetch latest emails", type="primary"):

            with st.spinner("Connecting to Gmail..."):

                try:
                    st.session_state.emails = fetch_latest_emails(10)
                    st.session_state.gmail_error = ""

                    st.success(
                        f"Successfully fetched "
                        f"{len(st.session_state.emails)} email(s)."
                    )

                except Exception as exc:

                    st.session_state.gmail_error = str(exc)
                    st.error(f"Could not fetch Gmail messages: {exc}")

    if active_emails:

        for index, email_item in enumerate(active_emails):

            with st.expander(
                f"{index + 1}. {email_item['subject']} — "
                f"{email_item['from']}"
            ):

                st.caption(f"Date: {email_item['date']}")

                st.write(email_item["body"][:3000])

                if st.button(
                    "Analyze this email",
                    key=f"analyze_mail_{app_mode}_{index}",
                ):

                    st.session_state.email_to_analyze = email_item["body"]
                    st.session_state.analyzer_input = email_item["body"]

                    st.info(
                        "Email selected. Now choose "
                        "AI Email Analyzer from the sidebar."
                    )

    else:

        st.info("No emails loaded yet.")


# ---------------------------------------------------------
# AI EMAIL ANALYZER
# ---------------------------------------------------------

elif page == "🧠 AI Email Analyzer":

    st.subheader("🧠 AI Email Analyzer")

    st.write(
        "Paste an email below or load one from your Gmail Inbox."
    )

    if (
        st.session_state.email_to_analyze
        and "analyzer_input" not in st.session_state
    ):
        st.session_state.analyzer_input = (
            st.session_state.email_to_analyze
        )

    email_text = st.text_area(
        "Email content",
        key="analyzer_input",
        height=260,
        placeholder="Paste the full email message here...",
    )

    if st.button(
        "✨ Analyze Email",
        type="primary",
        use_container_width=True,
    ):

        if not email_text.strip():

            st.warning("Please paste an email before analyzing.")

        else:

            with st.spinner("Analyzing your email..."):

                analysis, mode = analyze_email(email_text)

                st.session_state.last_analysis = analysis
                st.session_state.last_analysis_mode = mode

                # SAVE EXECUTION TRACE
                try:
                    st.session_state.last_trace = save_analysis_trace(
                        email_text,
                        analysis,
                        mode,
                        app_mode,
                    )

                except Exception as exc:
                    st.session_state.last_trace = None
                    st.warning(
                        f"Could not save execution trace: {exc}"
                    )

    # DISPLAY ANALYSIS RESULTS
    analysis = st.session_state.last_analysis

    if analysis:

        st.divider()

        st.caption(
            f"Analysis source: {st.session_state.last_analysis_mode}"
        )

        # AGENT EXECUTION TRACE
        if st.session_state.last_trace:

            st.markdown("### 🤖 Agent Execution Trace")

            st.json(st.session_state.last_trace)

            st.download_button(
                "📥 Download Execution Trace (JSON)",
                data=__import__("json").dumps(
                    st.session_state.last_trace,
                    indent=4,
                    ensure_ascii=False,
                ),
                file_name="MailMate_AI_Execution_Trace.json",
                mime="application/json",
            )

        # ANALYSIS METRICS
        a, b, c = st.columns(3)

        a.metric("Priority", analysis.priority)
        b.metric("Important", analysis.important)
        c.metric("Category", analysis.category)

        # SUMMARY
        st.markdown("### Summary")
        st.write(analysis.summary)

        # REASON
        st.markdown("### Why this priority?")
        st.write(analysis.reason)

        # TASKS AND DEADLINES
        col1, col2 = st.columns(2)

        with col1:

            st.markdown("### Extracted tasks")

            if analysis.tasks:
                for task in analysis.tasks:
                    st.write("☑️ " + task)
            else:
                st.write("No tasks identified.")

        with col2:

            st.markdown("### Deadlines")

            if analysis.deadlines:
                for deadline in analysis.deadlines:
                    st.write("📅 " + deadline)
            else:
                st.write("No deadlines identified.")

        # SUGGESTED ACTION
        st.markdown("### Suggested action")
        st.write(analysis.suggested_action)

        # SUGGESTED REPLY
        st.markdown("### Suggested reply")

        st.text_area(
            "Reply draft",
            value=analysis.reply_draft,
            height=150,
            key="reply_draft_display",
        )

        # PDF DOWNLOAD
        st.download_button(
            "⬇️ Download analysis as PDF",
            data=create_pdf(analysis),
            file_name="MailMate_AI_Analysis.pdf",
            mime="application/pdf",
        )

        # TXT REPORT
        txt_report = (
            f"Summary: {analysis.summary}\n"
            f"Priority: {analysis.priority}\n"
            f"Important: {analysis.important}\n"
            f"Reason: {analysis.reason}\n"
            f"Tasks: {analysis.tasks}\n"
            f"Deadlines: {analysis.deadlines}\n"
            f"Suggested action: {analysis.suggested_action}\n\n"
            f"Reply:\n{analysis.reply_draft}"
        )

        st.download_button(
            "⬇️ Download analysis as TXT",
            data=txt_report,
            file_name="MailMate_AI_Analysis.txt",
            mime="text/plain",
        )
# ---------------------------------------------------------
# GOOGLE CALENDAR
# ---------------------------------------------------------

elif page == "📅 Google Calendar":

    st.subheader("📅 Google Calendar")

    if app_mode == "Demo Mode":

        st.info(
            "Demo Mode: displaying sample calendar events. "
            "No real Google Calendar is accessed."
        )

    else:

        st.write(
            "View upcoming meetings and identify overlapping events."
        )

        if st.button(
            "🔄 Fetch upcoming meetings",
            type="primary",
        ):

            with st.spinner("Connecting to Google Calendar..."):

                try:
                    st.session_state.meetings = get_upcoming_events(
                        max_results=10
                    )

                    st.session_state.calendar_error = ""

                    st.success(
                        f"Loaded {len(st.session_state.meetings)} event(s)."
                    )

                except Exception as exc:

                    st.session_state.calendar_error = str(exc)
                    st.error(f"Could not load calendar events: {exc}")

    meetings = active_meetings

    if meetings:

        conflicts = get_conflicts(meetings)

        if conflicts:

            st.warning(
                f"Found {len(conflicts)} scheduling conflict(s)."
            )

            for conflict in conflicts:
                st.write("⚠️ " + format_conflict(conflict))

        else:

            st.success("No scheduling conflicts detected.")

        for index, meeting in enumerate(meetings, start=1):

            with st.container(border=True):

                if isinstance(meeting, dict):

                    title = (
                        meeting.get("summary")
                        or meeting.get("title")
                        or "Untitled meeting"
                    )

                    start = meeting.get("start", {})
                    end = meeting.get("end", {})

                    if isinstance(start, dict):
                        start = (
                            start.get("dateTime")
                            or start.get("date")
                            or ""
                        )

                    if isinstance(end, dict):
                        end = (
                            end.get("dateTime")
                            or end.get("date")
                            or ""
                        )

                    st.markdown(f"**{index}. {title}**")

                    st.write(f"Start: {safe_event_time(start)}")
                    st.write(f"End: {safe_event_time(end)}")

                    if meeting.get("location"):
                        st.caption(
                            "Location: " + str(meeting["location"])
                        )

                else:
                    st.write(meeting)

    else:

        st.info("No meetings loaded yet.")


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------

st.divider()

st.caption(
    "MailMate AI | CSE Project | "
    "Smart Email Summarization, Priority Detection "
    "and Calendar Management"
)
