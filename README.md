# 📧 MailMate AI – Your Smart Email Assistant

**AI-Powered Email Summarization, Priority Detection, Task Extraction and Calendar Management**

## 📌 About the Project

MailMate AI is an intelligent email assistant developed using Python and Streamlit. It integrates Gmail, Gemini AI and Google Calendar to help users manage emails efficiently.

The system summarizes lengthy emails, identifies important and urgent messages, detects priority levels, extracts tasks and deadlines, and displays upcoming calendar events.

## 🎯 Problem Statement

Managing large numbers of emails manually is time-consuming. Important messages, deadlines and meeting schedules can easily be missed.

MailMate AI addresses this problem by using Artificial Intelligence to analyze emails and organize important information in one dashboard.

## 🎯 Objectives

- Automate email summarization.
- Identify important and urgent emails.
- Classify emails into High, Medium and Low priority.
- Extract tasks and deadlines from emails.
- Integrate Gmail for email access.
- Integrate Google Calendar to view upcoming meetings.
- Identify scheduling conflicts.

## ✨ Key Features

1. **Gmail Integration:** Fetch and display emails using Gmail API.
2. **AI Email Summarization:** Generate short summaries of lengthy emails.
3. **Priority Detection:** Classify emails based on their importance.
4. **Urgency Detection:** Identify urgent messages requiring attention.
5. **Task Extraction:** Extract actionable tasks and deadlines.
6. **Google Calendar Integration:** View upcoming meetings.
7. **Conflict Detection:** Identify overlapping calendar events.
8. **Dashboard:** Access project features through a Streamlit interface.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Frontend and dashboard |
| Gemini AI | AI-powered email analysis |
| Gmail API | Email integration |
| Google Calendar API | Calendar management |
| Google OAuth 2.0 | Secure Google account authorization |
| Git and GitHub | Version control and project hosting |

## 🧩 Project Modules

### Module 1 – Gmail Integration
- Connect to Gmail using Google OAuth.
- Fetch emails from the inbox.
- Extract email content.

### Module 2 – AI Email Analyzer
- Summarize emails.
- Detect priority and urgency.
- Extract tasks and deadlines.

### Module 3 – Google Calendar
- Connect to Google Calendar.
- Display upcoming meetings.
- Detect scheduling conflicts.

### Module 4 – Frontend and Integration
- Develop the Streamlit dashboard.
- Integrate all project modules.
- Display results in a user-friendly interface.


## 📂 Project Structure

MailMate-AI/
│
├── app.py                 # Main Streamlit application
├── agent_trace.py         # Records agent execution traces
├── calendar_reader.py    # Google Calendar integration
├── gmail_reader.py       # Gmail integration
├── email_priority.py     # Email priority detection
├── free_summarizer.py    # Email summarization and fallback
├── demo_data.py          # Sample data for Demo Mode
├── test_calendar.py      # Calendar testing
│
├── .env.example          # Example environment variables
├── .gitignore            # Files excluded from Git
├── requirements.txt      # Python dependencies
├── README.md             # Project documentation
├── AGENT.md              # Agent behaviour and workflow
├── SAFETY.md             # Safety limitations
└── LICENSE               # MIT License

## ⚙️ Installation and Setup

### Step 1 – Clone the repository

```bash
git clone https://github.com/shrutikapadatari-pannu/MailMate-AI.git
```

### Step 2 – Open the project folder

```bash
cd MailMate-AI
```

### Step 3 – Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 – Configure API credentials

- Create a Gemini API key.
- Enable Gmail API and Google Calendar API in Google Cloud.
- Configure Google OAuth credentials.
- Place the required Google OAuth credentials file in the project folder.
- Configure your Gemini API key using the environment variable expected by the application.

**Security:** Never upload `.env`, API keys, `credentials.json` or `token.json` to GitHub. Keep them private and use the provided `.gitignore` rules.

### Step 5 – Run the application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

## 📊 Expected Output

The application provides:

- Gmail inbox and email details.
- AI-generated email summaries.
- Email priority and urgency classification.
- Extracted tasks and deadlines.
- Upcoming Google Calendar meetings.
- Scheduling conflict information.

## 🔮 Future Enhancements

- Automatic email reply suggestions.
- Email categorization.
- Smart reminders for deadlines.
- Meeting scheduling recommendations.
- Improved AI-based task management.
- Support for multiple email accounts.

## 👥 Team Members

| Member | Responsibility |
|---|---|
| Member 1 | Gmail Integration |
| Member 2 | AI Email Understanding |
| Member 3 | Google Calendar Integration |
| Member 4 | Frontend and System Integration |

*Replace these labels with the actual team members' names.*

## 🎓 Project Information

**Project Name:** MailMate AI  
**Domain:** Artificial Intelligence and Web Development  
**Programming Language:** Python  
**Framework:** Streamlit  
**License:** MIT License

## 📂 GitHub Repository

[MailMate AI – GitHub](https://github.com/shrutikapadatari-pannu/MailMate-AI)

---

**MailMate AI – Making Email Management Smarter, Faster and Easier.**
## ⚠️ Current Implementation Status and Limitations

MailMate AI currently provides Gmail integration, email analysis,
priority detection, task and deadline extraction, suggested replies,
Google Calendar integration, and execution trace generation.

Email analysis currently requires manual user interaction.
A complete unattended agent workflow that automatically runs
from a trigger to a final result without manual interaction
has not yet been implemented.

Execution traces record analysis decisions, tool-call information,
and results. They do not store the complete email body.
Instead, they store a content fingerprint and character count.

Demo Mode uses sample data and does not require a Google account.