import re


def detect_priority(email_text):
    text = email_text.lower()

    urgent_keywords = [
        "urgent",
        "immediately",
        "as soon as possible",
        "action required",
        "deadline",
        "last date",
        "due today",
        "important notice"
    ]

    job_keywords = [
        "interview",
        "job offer",
        "recruitment",
        "hiring",
        "placement",
        "resume shortlisted"
    ]

    college_keywords = [
        "exam",
        "assignment",
        "college",
        "university",
        "attendance",
        "semester",
        "result"
    ]

    if any(word in text for word in urgent_keywords):
        return "🔴 High Priority"

    elif any(word in text for word in job_keywords):
        return "🟠 Job / Career"

    elif any(word in text for word in college_keywords):
        return "🟡 College / Education"

    else:
        return "🟢 Normal"


def extract_deadline(email_text):
    patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b",
        r"\b(?:today|tomorrow|next week)\b"
    ]

    for pattern in patterns:
        match = re.search(pattern, email_text, re.IGNORECASE)

        if match:
            return match.group()

    return "No deadline detected"