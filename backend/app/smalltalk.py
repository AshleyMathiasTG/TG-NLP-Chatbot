"""
Lightweight smalltalk / greeting detector.

Used by the chat endpoint to short-circuit obvious greetings, thanks, and
goodbyes before they hit the LangGraph workflow. Avoids unnecessary LLM
calls and gives the user an immediate, contextual reply.
"""
from __future__ import annotations

import random
import re
from typing import Dict, List, Optional

# Patterns are matched against the entire (lower-cased, stripped) message.
# We require the message to be SHORT (typical greetings are <= 60 chars) so
# we don't accidentally short-circuit real questions that happen to contain
# the word "hi" or "thanks".

_GREETING_PATTERNS = [
    r"^(hi|hii+|hii+ya|hiya|hello+|helo+|hey+|heya|yo)[\s!.,]*$",
    r"^(good\s+(morning|afternoon|evening|day))[\s!.,]*$",
    r"^(hi|hello|hey)\s+(there|bot|ai|assistant|data\s*assistant)[\s!.,]*$",
    r"^(howdy|greetings|sup|what'?s\s+up|wassup)[\s!.,]*$",
    r"^(namaste|salaam|salam|hola|bonjour|ciao|guten\s+tag)[\s!.,]*$",
]

_HOW_ARE_YOU_PATTERNS = [
    r"^(how\s+are\s+you|how'?s\s+it\s+going|how\s+do\s+you\s+do)[\s?!.]*$",
    r"^(how\s+have\s+you\s+been|how\s+r\s+u)[\s?!.]*$",
    r"^(are\s+you\s+(there|online|ok|okay))[\s?!.]*$",
]

_THANKS_PATTERNS = [
    r"^(thanks|thank\s+you|thx|ty|much\s+appreciated|appreciate\s+it)[\s!.,]*$",
    r"^(thanks\s+a\s+lot|thanks\s+so\s+much|thank\s+you\s+so\s+much)[\s!.,]*$",
]

_GOODBYE_PATTERNS = [
    r"^(bye|goodbye|see\s+you|see\s+ya|cya|talk\s+to\s+you\s+later|ttyl|later|good\s+night|gn)[\s!.,]*$",
]

_WHO_ARE_YOU_PATTERNS = [
    r"^(who\s+are\s+you|what\s+are\s+you|what\s+can\s+you\s+do|"
    r"what\s+do\s+you\s+do|help)[\s?!.]*$",
    r"^(introduce\s+yourself|tell\s+me\s+about\s+yourself)[\s?!.]*$",
]


def _compile(patterns: List[str]) -> List[re.Pattern]:
    return [re.compile(p, re.IGNORECASE) for p in patterns]


_COMPILED: Dict[str, List[re.Pattern]] = {
    "greeting": _compile(_GREETING_PATTERNS),
    "how_are_you": _compile(_HOW_ARE_YOU_PATTERNS),
    "thanks": _compile(_THANKS_PATTERNS),
    "goodbye": _compile(_GOODBYE_PATTERNS),
    "who_are_you": _compile(_WHO_ARE_YOU_PATTERNS),
}

# Curated CFO/PM-style suggestions surfaced after smalltalk replies.
_DEFAULT_SUGGESTIONS = [
    "Show total contract value by project status",
    "Top 10 projects by estimated value with client and region",
    "Total invoice amount by month for 2023",
    "Average install rate by craft type this year",
    "Open punchlist items by priority across active projects",
    "OSHA-recordable safety incidents by project (last 12 months)",
]


def _pick(options: List[str]) -> str:
    return random.choice(options)


def detect_smalltalk(text: str) -> Optional[str]:
    """Return a smalltalk category name or None."""
    if not text:
        return None
    msg = text.strip().lower()
    if not msg or len(msg) > 80:
        return None

    for category, patterns in _COMPILED.items():
        for pat in patterns:
            if pat.match(msg):
                return category
    return None


def smalltalk_reply(category: str, preferred_language: Optional[str] = None) -> str:
    """Build a short, friendly reply for a smalltalk category."""
    ar = (preferred_language or "").lower() == "ar"

    if category == "greeting":
        if ar:
            return _pick([
                "مرحباً! أنا مساعد بيانات Rosendin Electric — كيف يمكنني مساعدتك اليوم؟",
                "أهلاً! اسألني عن المشاريع أو العقود أو الموظفين أو السلامة.",
            ])
        return _pick([
            "Hi! I’m your Rosendin Electric data assistant. Ask me about projects, contracts, invoices, safety, or workforce — or request a chart.",
            "Hello! Want to see something specific? I can pull totals, trends, or a chart from the database.",
            "Hey! Ready when you are. Try a CFO-style question like “Total contract value by project status”.",
        ])

    if category == "how_are_you":
        if ar:
            return "أنا بخير وجاهز للمساعدة! ما الذي تريد استكشافه في بياناتك اليوم؟"
        return _pick([
            "Doing great — database is online and ready. What would you like to look at?",
            "All systems green. What metric should I pull up first?",
        ])

    if category == "thanks":
        if ar:
            return "بكل سرور! إذا احتجت شيئاً آخر، فقط أخبرني."
        return _pick([
            "You're welcome! Anything else you’d like me to check?",
            "Glad to help. Want me to run a follow-up?",
        ])

    if category == "goodbye":
        if ar:
            return "إلى اللقاء! عُد متى احتجت أي تحليل."
        return _pick([
            "Goodbye! Come back any time you need a number.",
            "See you later — your data will be here when you need it.",
        ])

    if category == "who_are_you":
        if ar:
            return (
                "أنا مساعد بيانات Rosendin Electric. يمكنني تحويل أسئلتك بلغة طبيعية إلى استعلامات SQL "
                "وعرض الجداول والرسوم البيانية، والإجابة عن أسئلة المستندات (RAG)."
            )
        return (
            "I’m the Rosendin Electric data assistant. I translate plain-English "
            "questions into SQL on the Postgres database, return tables and "
            "charts, and can also answer from your uploaded documents (FSDs, "
            "specs, etc.) when document mode is on."
        )

    return "Hi! How can I help?"


def smalltalk_suggestions(preferred_language: Optional[str] = None) -> List[str]:
    """Pick a small, varied set of follow-up suggestions for after smalltalk."""
    # Shuffle deterministically per process tick so the UI feels fresh.
    pool = list(_DEFAULT_SUGGESTIONS)
    random.shuffle(pool)
    return pool[:5]
