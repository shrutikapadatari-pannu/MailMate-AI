\# MailMate AI – Safety and Security



\## 1. Purpose



MailMate AI is designed to help users analyze emails and review calendar information while protecting personal data and keeping users in control.



\## 2. Demo Mode



\- Demo Mode uses predefined sample emails and calendar events.

\- It does not require a personal Gmail or Google Calendar connection.

\- Sample data is used for demonstrations and testing.

\- No real email or calendar actions are performed in Demo Mode.



\## 3. Google Account Security



\- Gmail and Google Calendar access requires user authorization.

\- The application uses the configured Google API permissions.

\- The current Gmail and Calendar integrations are intended for reading information.

\- Google credentials and authentication tokens must never be committed to the public GitHub repository.



\## 4. API Key Protection



\- Gemini API keys must be stored in a local `.env` file.

\- The `.env` file must remain excluded through `.gitignore`.

\- `.env.example` contains only a placeholder value.

\- Users must never share their actual API keys publicly.



\## 5. User Control



\- Users select Demo Mode or Live Mode.

\- Users can review email analysis before taking action.

\- Suggested replies are drafts for user review.

\- The current application does not automatically send emails.

\- The current calendar integration reads events and detects scheduling conflicts; it does not automatically modify meetings.



\## 6. AI Output Limitations



\- AI-generated summaries, priority classifications, tasks, deadlines and replies may contain errors.

\- Users should verify important information before acting.

\- AI-generated content should not be treated as a replacement for human judgment.



\## 7. Data Privacy



\- Avoid sharing sensitive personal information during demonstrations.

\- Use sample data whenever possible for public presentations.

\- Do not upload private credentials, API keys, access tokens or personal email data to GitHub.



\## 8. Sandbox and Automated Actions



The current version supports Demo Mode with sample data, but it does not yet implement a complete sandboxed automated-action system.



Any future automated actions should use test data, clear permission boundaries, user approval for sensitive operations and appropriate execution logging.



\## 9. Responsible Use



MailMate AI must not be used to:

\- Send unsolicited or spam emails.

\- Access accounts without authorization.

\- Expose private email or calendar information.

\- Perform destructive actions without appropriate authorization and confirmation.



\## 10. Security Goal



The project aims to provide a transparent, user-controlled and privacy-conscious email assistant.

