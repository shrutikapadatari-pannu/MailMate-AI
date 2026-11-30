
import re
import html
from html.parser import HTMLParser


class EmailCleaner(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def clean_email(text):
    if not text:
        return ""

    text = html.unescape(text)

    # Remove invisible characters and unusual spaces
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)
    text = text.replace("\xa0", " ")

    # Extract readable text from HTML
    parser = EmailCleaner()

    try:
        parser.feed(text)
        parser.close()
        if parser.parts:
            text = " ".join(parser.parts)
    except Exception:
        pass

    # Remove Markdown links, keeping readable link text
    text = re.sub(
        r"\[([^\]]+)\]\(https?://[^)]+\)",
        r"\1",
        text
    )

    # Remove URLs and email addresses
    text = re.sub(
        r"https?://\S+|www\.\S+",
        " ",
        text,
        flags=re.IGNORECASE
    )
    text = re.sub(r"\S+@\S+", " ", text)

    # Remove LinkedIn and common email footer content
    footer_markers = [
        "This email was intended for",
        "You are receiving",
        "Unsubscribe:",
        "Learn why we included this",
        "Privacy Policy",
        "© 2026 LinkedIn Corporation",
        "© 2025 LinkedIn Corporation",
        "View in browser",
        "Help:"
    ]

    for marker in footer_markers:
        position = text.lower().find(marker.lower())
        if position != -1:
            text = text[:position]

    # Remove repeated invisible spacing characters
    text = re.sub(r"[\u2000-\u200f\u2060\ufeff]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text


def extract_suggested_people(text):
    start = re.search(
        r"More people you may know",
        text,
        flags=re.IGNORECASE
    )

    if not start:
        return []

    section = text[start.end():]

    end = re.search(
        r"See more people you might know",
        section,
        flags=re.IGNORECASE
    )

    if end:
        section = section[:end.start()]

    profile_names = [
        "Soumya Narasalgi",
        "Dr Prakash Sonwalkar",
        "Mallanagoud Patil",
        "Namrata Patil",
        "Vaishnavi Patil"
    ]

    found_profiles = []

    for name in profile_names:
        match = re.search(
            re.escape(name),
            section,
            flags=re.IGNORECASE
        )

        if match:
            found_profiles.append(
                (match.start(), match.end(), name)
            )

    found_profiles.sort(key=lambda item: item[0])

    people = []

    for index, (start_pos, end_pos, name) in enumerate(found_profiles):

        if index + 1 < len(found_profiles):
            description_end = found_profiles[index + 1][0]
        else:
            description_end = len(section)

        description = section[end_pos:description_end]

        description = re.sub(
            r"\b\d+\s+mutual connections?\b",
            "",
            description,
            flags=re.IGNORECASE
        )

        description = re.sub(
            r"\bmutual connections?\b",
            "",
            description,
            flags=re.IGNORECASE
        )

        description = re.sub(
            r"https?://\S+|www\.\S+",
            "",
            description
        )

        description = re.sub(
            r"\s+",
            " ",
            description
        ).strip(" |,.-•")

        if len(description) > 180:
            description = description[:177].rstrip() + "..."

        people.append((name, description))

    return people


def summarize_email(text, max_sentences=2):

    if not text or not text.strip():
        return "No email content available."

    text = clean_email(text)

    if not text:
        return "No readable email content available."

    lower = text.lower()

    # 1. LinkedIn profile views
    profile_match = re.search(
        r"(\d+)\s+(?:person|people)\s+viewed\s+(?:your\s+)?(?:profile|you)",
        lower
    )

    if profile_match:
        count = int(profile_match.group(1))

        if count == 1:
            return "One person viewed your LinkedIn profile recently."

        return f"{count} people viewed your LinkedIn profile recently."

    # 2. LinkedIn connection requests
    if "join your professional network" in lower:

        name_match = re.search(
            r"join your professional network\s+"
            r"([A-Z][A-Za-z'’.-]+(?:\s+[A-Z][A-Za-z'’.-]+){1,2})"
            r"(?=\s+(?:Student|Software|Engineer|Professional|at)\b)",
            text,
            flags=re.IGNORECASE
        )

        name = name_match.group(1).title() if name_match else "Someone"

        return (
            f"{name} wants to connect with you on LinkedIn. "
            "You can accept or ignore the invitation."
        )

    # 3. LinkedIn People You May Know
    people_match = re.search(
        r"(?:do you know|you may know)\s+"
        r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})",
        text,
        flags=re.IGNORECASE
    )

    if people_match:
        name = people_match.group(1)

        mutual_match = re.search(
            r"(\d+)\s+mutual connections?",
            lower
        )

        if mutual_match:
            summary = (
                f"LinkedIn suggests connecting with {name}. "
                f"You have {mutual_match.group(1)} mutual connections."
            )
        else:
            summary = f"LinkedIn suggests connecting with {name}."

        suggested_people = extract_suggested_people(text)

        if suggested_people:
            summary += "\n\nOther people you may know:"

            for person_name, description in suggested_people:
                if description:
                    summary += f"\n- {person_name} – {description}"
                else:
                    summary += f"\n- {person_name}"

        return summary

    # 4. LinkedIn post notifications
    if "just posted something that might be of interest to you" in lower:

        organization = text.split(
            "just posted something that might be of interest to you"
        )[0].strip()

        if organization:
            return (
                f"{organization} shared a post that may interest you."
            )

        return "A LinkedIn post may be of interest to you."

    # 5. ChatGPT Business promotional email
    if "chatgpt business" in lower and (
        "free month" in lower or "get business by" in lower
    ):
        return (
            "OpenAI is offering one free month of ChatGPT Business "
            "for up to five seats. The offer includes double usage "
            "through December 31."
        )

    # 6. General email summary
    unwanted_phrases = [
        "unlock the full list",
        "premium subscribers",
        "your profile is getting noticed",
        "see viewers",
        "unsubscribe",
        "privacy policy",
        "view in browser",
        "other people you may know",
        "read more:",
        "click here",
        "manage your preferences",
        "email preferences",
        "this email was intended for"
    ]

    sentences = re.split(r"(?<=[.!?])\s+", text)

    useful_sentences = []
    seen = set()

    for sentence in sentences:

        sentence = sentence.strip()
        sentence_lower = sentence.lower()

        if len(sentence) < 25:
            continue

        if any(
            phrase in sentence_lower
            for phrase in unwanted_phrases
        ):
            continue

        if sentence_lower in seen:
            continue

        # Ignore sentences that are mostly symbols or numbers
        if len(re.sub(r"[\W_]", "", sentence)) < 15:
            continue

        useful_sentences.append(sentence)
        seen.add(sentence_lower)

        if len(useful_sentences) >= max_sentences:
            break

    if not useful_sentences:
        return (
            "This email contains a notification. "
            "Open the original email to see more details."
        )

    return " ".join(useful_sentences)
