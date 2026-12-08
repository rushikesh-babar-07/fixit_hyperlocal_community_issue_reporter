"""Gemini-powered issue assistance for FixIt 2.0.

The model only proposes metadata. The citizen chooses what to submit and
administrators retain authority over status and resolution decisions.
"""
import json
import os
import re

from google import genai
from google.genai import types


ALLOWED_CATEGORIES = {"Road", "Water", "Electricity", "Garbage", "Other"}
ALLOWED_SEVERITIES = {"Low", "Medium", "High", "Critical"}


class AIServiceError(Exception):
    """Raised when Gemini is unavailable or returns unusable output."""


def _extract_json(text):
    """Parse JSON while tolerating a fenced response from the model."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^\x60{3}(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*\x60{3}$", "", cleaned)
    try:
        return json.loads(cleaned)
    except (TypeError, json.JSONDecodeError) as exc:
        raise AIServiceError("Gemini returned an invalid response.") from exc


def analyze_issue(title, description, location, existing_issues=None):
    """Suggest category, severity, priority and possible duplicate issue IDs."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise AIServiceError("Gemini is not configured. Add GEMINI_API_KEY to your environment.")

    candidates = []
    for issue in (existing_issues or [])[:20]:
        candidates.append({
            "id": int(issue["id"]),
            "title": str(issue["title"])[:150],
            "location": str(issue.get("location", ""))[:200],
            "category": str(issue.get("category", ""))[:50],
            "status": str(issue.get("status", ""))[:30],
        })

    prompt = f"""
You are the civic issue triage assistant for FixIt, a community issue reporting platform.
Analyze the citizen's report and return concise, practical suggestions.

Citizen report:
Title: {title}
Description: {description}
Location: {location}

Existing reports (possible duplicates; use only these exact IDs):
{json.dumps(candidates, ensure_ascii=False)}

Rules:
- Choose exactly one category from Road, Water, Electricity, Garbage, Other.
- Severity must be Low, Medium, High, or Critical. Judge only from supplied facts.
- priority_score is an integer from 1 to 5, as a suggested triage score, not an official decision.
- duplicate_issue_ids may contain only IDs from the existing reports list.
- Do not claim that an issue is verified, dangerous, resolved, or definitely duplicated.
- If no plausible duplicate exists, return an empty duplicate_issue_ids array.
- Keep summary under 35 words and advice under 45 words.
- Return JSON only, matching the requested fields.
"""
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "category": {"type": "STRING", "enum": ["Road", "Water", "Electricity", "Garbage", "Other"]},
            "severity": {"type": "STRING", "enum": ["Low", "Medium", "High", "Critical"]},
            "priority_score": {"type": "INTEGER", "minimum": 1, "maximum": 5},
            "summary": {"type": "STRING"},
            "advice": {"type": "STRING"},
            "duplicate_issue_ids": {"type": "ARRAY", "items": {"type": "INTEGER"}},
        },
        "required": ["category", "severity", "priority_score", "summary", "advice", "duplicate_issue_ids"],
    }

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.2,
                max_output_tokens=600,
            ),
        )
        data = _extract_json(response.text)
    except AIServiceError:
        raise
    except Exception as exc:
        raise AIServiceError("Gemini is temporarily unavailable. Please try again.") from exc

    if not isinstance(data, dict):
        raise AIServiceError("Gemini returned an unexpected response.")

    category = data.get("category")
    severity = data.get("severity")
    try:
        priority = int(data.get("priority_score", 3))
    except (TypeError, ValueError):
        priority = 3

    allowed_ids = {item["id"] for item in candidates}
    duplicate_ids = data.get("duplicate_issue_ids", [])
    if not isinstance(duplicate_ids, list):
        duplicate_ids = []
    duplicate_ids = [
        int(value) for value in duplicate_ids
        if str(value).isdigit() and int(value) in allowed_ids
    ]

    return {
        "category": category if category in ALLOWED_CATEGORIES else "Other",
        "severity": severity if severity in ALLOWED_SEVERITIES else "Medium",
        "priority_score": max(1, min(5, priority)),
        "summary": str(data.get("summary", "Review the report details before submission."))[:240],
        "advice": str(data.get("advice", "Add clear details and a precise location if possible."))[:300],
        "duplicate_issue_ids": duplicate_ids,
    }
