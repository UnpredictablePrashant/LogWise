import re

SERVICE_PATTERN = re.compile(r"([a-z0-9-]+-service)", re.IGNORECASE)
WORD_PATTERN = re.compile(r"[^a-z0-9\-\s]")


def clean_log_text(log: str) -> str:
    text = log.strip().lower()
    text = re.sub(r"^\d{4}-\d{2}-\d{2}[ t]\d{2}:\d{2}:\d{2}\s+", "", text)
    text = WORD_PATTERN.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_service(log: str) -> str | None:
    match = SERVICE_PATTERN.search(log)
    return match.group(1).lower() if match else None


def extract_keywords(text: str) -> list[str]:
    keywords = ["error", "timeout", "failed", "warning", "cpu", "memory", "network", "auth", "database"]
    return [k for k in keywords if k in text]
