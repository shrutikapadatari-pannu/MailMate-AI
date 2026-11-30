\# MailMate AI – Agent Workflow



\## 1. Overview



MailMate AI is an AI-powered email assistant developed using Python and Streamlit. It helps users understand emails, identify important messages, extract tasks and deadlines, and review calendar scheduling conflicts.



\## 2. Agent Workflow



The current application follows this workflow:



1\. \*\*Input:\*\* Receives email content from Demo Mode sample data or the Gmail Inbox in Live Mode.

2\. \*\*Email Processing:\*\* Extracts and cleans the email text.

3\. \*\*Email Analysis:\*\* Uses Gemini AI when configured and available. Otherwise, it uses a rule-based fallback.

4\. \*\*Priority Detection:\*\* Classifies emails as High, Medium, or Low priority.

5\. \*\*Importance Detection:\*\* Identifies emails that may require attention.

6\. \*\*Task Extraction:\*\* Identifies action items from email content.

7\. \*\*Deadline Extraction:\*\* Detects deadlines mentioned in emails.

8\. \*\*Reply Suggestion:\*\* Generates a suggested email reply.

9\. \*\*Calendar Review:\*\* Displays upcoming meetings and identifies scheduling conflicts.

10\. \*\*Export:\*\* Allows users to download analysis results as PDF or TXT files.



\## 3. Application Modes



\### Demo Mode

\- Uses predefined sample emails and calendar events.

\- Does not require a personal Google account.

\- Supports demonstration and testing without accessing personal data.



\### Live Mode

\- Connects to Gmail and Google Calendar using Google APIs.

\- Uses the permissions configured by the user.

\- Retrieves email and calendar information for analysis.



\## 4. AI and Fallback Processing



MailMate AI uses Google's Gemini API for email analysis when a valid API key is configured and the service is available.



If Gemini is unavailable or not configured, the application uses a rule-based fallback to provide basic email analysis.



\## 5. User Control



\- Users choose whether to use Demo Mode or Live Mode.

\- Google account access requires user authorization.

\- Suggested replies are generated for review; they are not automatically sent.

\- The application displays analysis results for the user to review.



\## 6. Current Implementation Limitations



The current version is an interactive Streamlit email-assistant application.



It does not yet implement a fully unattended agent execution system, persistent per-run decision traces, or automated external actions.



These capabilities should not be considered implemented until they are developed and tested.



\## 7. Technology Stack



\- Python

\- Streamlit

\- Google Gemini API

\- Gmail API

\- Google Calendar API

\- ReportLab

\- Python-dotenv



\## 8. Project Goal



The goal of MailMate AI is to reduce email-management effort by helping users understand important messages, organize tasks, identify deadlines, and manage meeting schedules.

