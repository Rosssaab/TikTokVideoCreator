"""Generate TikTok titles and descriptions for PocketLawyer.life promo videos."""

from __future__ import annotations

import json
import os
import random
import re
from dataclasses import dataclass, field

from slide_text_layout import normalize_texts_boxes

SETTINGS_PATH = os.path.join(os.path.dirname(__file__), "app_settings.json")

PRODUCT_NAME = "PocketLawyer"
PRODUCT_URL = "PocketLawyer.life"
PRODUCT_TAGLINE = "AI legal guidance for UK issues — without the £400/hour solicitor bill."

# Lines that are UI walk-through narration — never use in marketing copy.
_WALKTHROUGH_RE = re.compile(
    r"\b("
    r"next screen|previous chat|load a|terms and conditions|privacy policy|"
    r"as you go into|on the site|click here|sign up|log in|login|"
    r"read the terms|hold anything|end of this video|by the end of"
    r")\b",
    re.I,
)

_MONEY_RE = re.compile(
    r"(£\s?\d[\d,]*(?:\.\d+)?|\$\s?\d[\d,]*(?:\.\d+)?|\d+\s*(?:pounds?|quid))\s*(?:/|per)?\s*(?:an?\s+)?hour",
    re.I,
)
_MONEY_SIMPLE_RE = re.compile(r"£\s?\d[\d,]+|\$\s?\d[\d,]+", re.I)

BASE_TIKTOK_TAGS = ["#fyp", "#foryoupage", "#tiktokuk", "#uktiktok", "#learnontiktok"]

PRODUCT_TAGS = [
    "#pocketlawyer", "#ailawyer", "#legaltech", "#legaladvice", "#uklaw",
    "#affordablelegal", "#onlinelegal", "#lawtok", "#knowyourrights",
]

PRODUCT_SEARCH_PHRASES = [
    "pocket lawyer",
    "pocketlawyer.life",
    "ai legal advice uk",
    "online legal help uk",
    "affordable legal advice",
    "solicitor alternative uk",
]

# PocketLawyer.life subject areas (matches site categories).
SUBJECT_CATALOG: dict[str, dict] = {
    "parking_fines": {
        "label": "parking fines",
        "short": "parking ticket",
        "keywords": (
            "parking fine", "parking ticket", "pcn", "penalty charge",
            "council fine", "private parking", "car park fine", "parking charge",
            "appeal parking", "parking notice",
        ),
        "hooks": [
            "Got a parking ticket? Don't panic-pay it yet 👇",
            "Council PCN or private parking fine? Know your rights first",
            "That parking fine might not be as enforceable as you think",
            "POV: you got a parking ticket and almost paid it straight away 😬",
            "Parking fine in the post? Watch this before you pay",
        ],
        "value_lines": [
            "{product} is an AI lawyer for UK parking fines — council PCNs and private car parks.",
            "Fight or appeal a parking fine with plain-English guidance from {product}.",
            "Unfair parking ticket? {product} walks you through your UK rights step by step.",
        ],
        "search_phrases": [
            "parking fine uk",
            "pcn appeal",
            "private parking fine",
            "council parking ticket",
            "parking ticket appeal",
            "should i pay parking fine",
        ],
        "hashtags": ["#parkingfine", "#pcn", "#parkingticket", "#ukmotorist", "#drivinguk"],
    },
    "pip_benefits": {
        "label": "PIP disability benefits",
        "short": "PIP claim",
        "keywords": ("pip ", "personal independence", "disability benefit", "dwp pip", "pip appeal", "pip assessment"),
        "hooks": [
            "PIP claim refused or scored low? Don't give up 👇",
            "PIP assessment coming up? Know this first",
            "Most people don't know they can challenge a PIP decision",
        ],
        "value_lines": [
            "{product} helps with PIP claims, reviews and appeals — explained in plain English.",
        ],
        "search_phrases": ["pip appeal uk", "pip claim help", "dwp pip decision", "pip assessment tips"],
        "hashtags": ["#pip", "#disabilitybenefits", "#dwp", "#ukbenefits"],
    },
    "contracts": {
        "label": "contracts",
        "short": "contract",
        "keywords": ("contract", "tenancy agreement", "employment contract", "small print", "clause"),
        "hooks": [
            "Signing something you don't fully understand? Stop 👇",
            "That contract clause could cost you — here's what to check",
        ],
        "value_lines": ["{product} explains tenancy and employment contracts without the jargon."],
        "search_phrases": ["contract advice uk", "tenancy agreement help", "employment contract rights"],
        "hashtags": ["#contract", "#tenancy", "#employmentlaw"],
    },
    "housing": {
        "label": "housing and renting",
        "short": "renting issue",
        "keywords": ("landlord", "tenant", "renting", "tenancy", "eviction", "deposit", "section 21", "housing"),
        "hooks": [
            "Landlord issue? Know your rights before you reply 👇",
            "Renting in the UK? This could save your deposit",
        ],
        "value_lines": ["{product} covers landlord and tenant problems across the UK."],
        "search_phrases": ["tenant rights uk", "landlord dispute", "renting advice uk", "deposit dispute"],
        "hashtags": ["#tenantrights", "#landlord", "#renting", "#housinguk"],
    },
    "employment": {
        "label": "work and employment",
        "short": "work issue",
        "keywords": ("employment", "workplace", "grievance", "disciplinary", "dismissal", "redundancy", "unfair dismissal", "boss"),
        "hooks": [
            "Work problem? Don't walk into a meeting unprepared 👇",
            "Facing disciplinary action at work? Watch this first",
        ],
        "value_lines": ["{product} helps with grievances, discipline and dismissal — step by step."],
        "search_phrases": ["employment rights uk", "unfair dismissal", "workplace grievance", "redundancy rights"],
        "hashtags": ["#employmentlaw", "#workrights", "#ukjobs"],
    },
    "consumer": {
        "label": "consumer rights",
        "short": "refund issue",
        "keywords": ("refund", "faulty goods", "consumer rights", "trading standards", "warranty", "chargeback"),
        "hooks": [
            "Company refusing a refund? You might still have rights 👇",
            "Faulty product? Don't let them fob you off",
        ],
        "value_lines": ["{product} explains refunds and faulty goods under UK consumer law."],
        "search_phrases": ["consumer rights uk", "refund refused", "faulty goods rights"],
        "hashtags": ["#consumerrights", "#refund", "#shopping"],
    },
    "debt": {
        "label": "debt and court judgments",
        "short": "debt problem",
        "keywords": ("debt", "bailiff", "ccj", "creditor", "county court judgment", "bankruptcy"),
        "hooks": [
            "Debt letter or CCJ arrived? Don't ignore it — but don't panic either 👇",
            "Bailiffs mentioned? Know your rights first",
        ],
        "value_lines": ["{product} guides you through debt, CCJs and creditor pressure in the UK."],
        "search_phrases": ["ccj help uk", "bailiff rights", "debt advice uk"],
        "hashtags": ["#debtadvice", "#ccj", "#moneytips"],
    },
    "small_claims": {
        "label": "small claims",
        "short": "money owed",
        "keywords": ("small claims", "money owed", "mcol", "county court", "claim back"),
        "hooks": [
            "Someone owes you money? You might not need a solicitor 👇",
            "Small claim worth pursuing? Here's how to start",
        ],
        "value_lines": ["{product} helps with money owed and MCOL small claims online."],
        "search_phrases": ["small claims court uk", "money owed legal action", "mcol online"],
        "hashtags": ["#smallclaims", "#moneyowed", "#legalhelp"],
    },
    "insurance": {
        "label": "insurance disputes",
        "short": "insurance claim",
        "keywords": ("insurance claim", "insurer refused", "insurance dispute", "policy refused"),
        "hooks": [
            "Insurance claim refused? Fight back with the right approach 👇",
        ],
        "value_lines": ["{product} helps when insurers refuse or delay valid claims."],
        "search_phrases": ["insurance claim refused uk", "insurance dispute help"],
        "hashtags": ["#insurance", "#insuranceclaim"],
    },
    "divorce": {
        "label": "divorce and separation",
        "short": "separation",
        "keywords": ("divorce", "separation", "custody", "child arrangement", "financial settlement"),
        "hooks": [
            "Separating? Get the basics right before you agree to anything 👇",
        ],
        "value_lines": ["{product} covers separation, children and money — without the huge legal fees."],
        "search_phrases": ["divorce advice uk", "separation rights", "child custody uk"],
        "hashtags": ["#divorce", "#familylaw", "#separation"],
    },
    "benefits": {
        "label": "benefits and Universal Credit",
        "short": "benefits decision",
        "keywords": ("universal credit", "benefits appeal", "dwp", "housing benefit", "council tax benefit"),
        "hooks": [
            "Benefits decision wrong? You can challenge it 👇",
        ],
        "value_lines": ["{product} helps with DWP decisions, appeals and Universal Credit issues."],
        "search_phrases": ["universal credit appeal", "benefits advice uk", "dwp decision challenge"],
        "hashtags": ["#universalcredit", "#benefits", "#dwp"],
    },
    "neighbours": {
        "label": "neighbour disputes",
        "short": "neighbour dispute",
        "keywords": ("neighbour", "noise complaint", "boundary dispute", "antisocial", "asb"),
        "hooks": [
            "Neighbour driving you mad? There's a proper way to handle it 👇",
        ],
        "value_lines": ["{product} covers noise, boundaries and neighbour disputes in the UK."],
        "search_phrases": ["neighbour dispute uk", "noise complaint rights"],
        "hashtags": ["#neighbours", "#noisecomplaint"],
    },
    "wills": {
        "label": "wills and probate",
        "short": "will or probate",
        "keywords": ("will ", "probate", "estate", "power of attorney", "inheritance"),
        "hooks": [
            "Will or probate question? Get clear answers before you pay a solicitor 👇",
        ],
        "value_lines": ["{product} explains wills, estates and power of attorney in plain English."],
        "search_phrases": ["will advice uk", "probate help", "power of attorney uk"],
        "hashtags": ["#wills", "#probate", "#estateplanning"],
    },
    "travel": {
        "label": "holidays and travel",
        "short": "travel claim",
        "keywords": ("flight delay", "holiday cancelled", "travel refund", "airline compensation"),
        "hooks": [
            "Holiday or flight ruined? You might be owed compensation 👇",
        ],
        "value_lines": ["{product} helps with cancellations, delays and travel refunds."],
        "search_phrases": ["flight delay compensation uk", "holiday refund rights"],
        "hashtags": ["#travel", "#flightdelay", "#holiday"],
    },
    "council": {
        "label": "council and benefits",
        "short": "council issue",
        "keywords": ("council tax", "council complaint", "housing benefit", "local council"),
        "hooks": [
            "Council issue stacking up? Know how to push back properly 👇",
        ],
        "value_lines": ["{product} helps with council tax, housing benefit and council disputes."],
        "search_phrases": ["council tax help", "council complaint uk"],
        "hashtags": ["#counciltax", "#localcouncil"],
    },
}

DEFAULT_SUBJECT = "legal_help"
SUBJECT_CATALOG[DEFAULT_SUBJECT] = {
    "label": "legal issues",
    "short": "legal problem",
    "keywords": ("legal advice", "legal issue", "legal problem", "know your rights", "solicitor"),
    "hooks": [
        "Need legal advice without paying £400/hour? Help is here 👇",
        "Legal problem keeping you up at night? There's a cheaper way",
    ],
    "value_lines": [
        "{product} is an AI lawyer for everyday UK legal issues — plain English, fast answers.",
    ],
    "search_phrases": ["legal advice uk", "cheap solicitor alternative", "know your rights uk"],
    "hashtags": ["#legaladvice", "#legalhelp", "#lawtips"],
}


@dataclass
class VideoBrief:
    """Marketing signals extracted from slide captions."""

    primary_subject: str = DEFAULT_SUBJECT
    subject_label: str = "legal issues"
    subject_short: str = "legal problem"
    topics: list[str] = field(default_factory=list)
    has_lawyer_cost_angle: bool = False
    money_mention: str = ""
    pain_question: str = ""
    raw_opening: str = ""


def load_focus_tags() -> str:
    if not os.path.exists(SETTINGS_PATH):
        return "#pocketlawyer #legaladvice"
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as handle:
            data = json.load(handle)
        saved = str(data.get("app_settings", {}).get("tiktok_focus_tags", "") or "").strip()
        return saved or "#pocketlawyer #legaladvice"
    except Exception:
        return "#pocketlawyer #legaladvice"


def save_focus_tags(text: str) -> None:
    data: dict = {}
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            data = {}
    app_settings = data.setdefault("app_settings", {})
    app_settings["tiktok_focus_tags"] = (text or "").strip()
    with open(SETTINGS_PATH, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def parse_focus_tags(text: str) -> list[str]:
    if not text:
        return []
    tags: list[str] = []
    seen: set[str] = set()
    for raw in re.split(r"[\s,;]+", text.strip()):
        token = raw.strip().strip("\"'")
        if not token:
            continue
        if not token.startswith("#"):
            token = f"#{re.sub(r'[^A-Za-z0-9_]', '', token)}"
        token = token.lower()
        if len(token) <= 2 or token in seen:
            continue
        seen.add(token)
        tags.append(token)
    return tags


def slide_caption_parts(overlay: dict) -> list[str]:
    texts, _ = normalize_texts_boxes(overlay or {})
    parts: list[str] = []
    for text in texts:
        cleaned = (text or "").strip()
        if cleaned:
            parts.append(cleaned)
    if not parts:
        transcript = str((overlay or {}).get("voice_transcript") or "").strip()
        if transcript:
            parts.append(transcript)
    return parts


def collect_slide_captions(video_editor_tab) -> list[dict]:
    if video_editor_tab is None:
        return []

    if hasattr(video_editor_tab, "flush_all_group_widgets"):
        video_editor_tab.flush_all_group_widgets()

    groups_data = getattr(video_editor_tab, "groups_data", None) or []
    slides: list[dict] = []

    for group_index, group_data in enumerate(groups_data):
        widget = group_data.get("widget")
        if widget is not None and getattr(widget, "is_placeholder", False):
            continue

        if widget is not None and hasattr(widget, "get_group_data"):
            data = widget.get_group_data()
        else:
            data = group_data

        images = list(data.get("images") or [])
        overlays = data.get("image_overlays") or {}
        if not images:
            legacy = (data.get("text") or "").strip()
            if legacy:
                slides.append(
                    {
                        "group": group_index + 1,
                        "slide": 1,
                        "parts": [legacy],
                        "combined": legacy,
                    }
                )
            continue

        for image_index, image_path in enumerate(images):
            parts = slide_caption_parts(overlays.get(image_path, {}))
            if not parts:
                continue
            slides.append(
                {
                    "group": group_index + 1,
                    "slide": image_index + 1,
                    "parts": parts,
                    "combined": " ".join(parts),
                }
            )

    return slides


def format_slide_preview(slides: list[dict]) -> str:
    if not slides:
        return ""
    blocks: list[str] = []
    for item in slides:
        header = f"Group {item['group']}, slide {item['slide']}"
        body = "\n".join(item["parts"])
        blocks.append(f"{header}\n{body}")
    return "\n\n".join(blocks)


def _meaningful_lines(slides: list[dict]) -> list[str]:
    lines: list[str] = []
    for item in slides:
        for part in item["parts"]:
            chunk = re.sub(r"\s+", " ", part).strip()
            if not chunk or _WALKTHROUGH_RE.search(chunk):
                continue
            lines.append(chunk)
    return lines


def _extract_money(text: str) -> str:
    match = _MONEY_RE.search(text)
    if match:
        return re.sub(r"\s+", "", match.group(0).replace("per", "/"))
    match = _MONEY_SIMPLE_RE.search(text)
    if match:
        return re.sub(r"\s+", "", match.group(0))
    return ""


def _extract_question(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if "?" not in text:
        return ""
    before = text.split("?", 1)[0].strip() + "?"
    if len(before) < 12 or _WALKTHROUGH_RE.search(before):
        return ""
    return before[:120]


def _score_subject(text: str, subject_key: str, catalog_entry: dict) -> int:
    lower = text.lower()
    score = 0
    for kw in catalog_entry["keywords"]:
        if kw in lower:
            score += 2 + len(kw.split())
    return score


def _subject_from_focus_tags(focus_tags: list[str]) -> str | None:
    for tag in focus_tags:
        key = tag.lstrip("#").replace("_", " ").lower()
        for subject_key, entry in SUBJECT_CATALOG.items():
            if subject_key == DEFAULT_SUBJECT:
                continue
            if key in entry["label"].lower() or key in " ".join(entry["keywords"]):
                return subject_key
            for kw in entry["keywords"]:
                if key in kw.replace(" ", ""):
                    return subject_key
    return None


def detect_primary_subject(text: str, focus_tags: list[str]) -> str:
    from_focus = _subject_from_focus_tags(focus_tags)
    if from_focus:
        return from_focus

    scores: list[tuple[int, str]] = []
    for subject_key, entry in SUBJECT_CATALOG.items():
        if subject_key == DEFAULT_SUBJECT:
            continue
        score = _score_subject(text, subject_key, entry)
        if score > 0:
            scores.append((score, subject_key))

    if scores:
        scores.sort(reverse=True)
        return scores[0][1]
    return DEFAULT_SUBJECT


def _subject_entry(subject_key: str) -> dict:
    return SUBJECT_CATALOG.get(subject_key, SUBJECT_CATALOG[DEFAULT_SUBJECT])


def analyze_video(slides: list[dict], focus_tags: list[str]) -> VideoBrief:
    combined = " ".join(s["combined"] for s in slides)
    meaningful = _meaningful_lines(slides)
    opening = meaningful[0] if meaningful else (slides[0]["combined"] if slides else "")

    primary = detect_primary_subject(combined, focus_tags)
    entry = _subject_entry(primary)

    brief = VideoBrief(
        primary_subject=primary,
        subject_label=entry["label"],
        subject_short=entry["short"],
        raw_opening=opening,
        money_mention=_extract_money(combined),
        pain_question=_extract_question(opening) or _extract_question(combined),
        topics=[primary],
    )

    lower = combined.lower()
    brief.has_lawyer_cost_angle = (
        ("lawyer" in lower or "solicitor" in lower)
        and (
            "hour" in lower
            or "charge" in lower
            or "£" in combined
            or "expensive" in lower
            or "exorbitant" in lower
        )
    )
    return brief


def _format_product(text: str) -> str:
    return text.format(product=PRODUCT_URL, name=PRODUCT_NAME, subject="{subject}")


def _pick_hook(brief: VideoBrief, focus_tags: list[str]) -> str:
    entry = _subject_entry(brief.primary_subject)
    pools = list(entry.get("hooks", []))

    if brief.has_lawyer_cost_angle:
        rate = brief.money_mention or "£400/hour"
        pools.extend([
            f"Legal fees are {rate}. I use {PRODUCT_URL} instead 👇",
            f"Why pay {rate} when {PRODUCT_URL} can help with your {brief.subject_short}?",
        ])

    # Prefer subject hooks over the first-slide question (often not the best hook).
    if (
        brief.pain_question
        and 15 <= len(brief.pain_question) <= 95
        and brief.primary_subject == DEFAULT_SUBJECT
        and random.random() < 0.25
    ):
        return brief.pain_question

    if not pools:
        pools = SUBJECT_CATALOG[DEFAULT_SUBJECT]["hooks"]
    return random.choice(pools)


def _pick_value_line(brief: VideoBrief) -> str:
    entry = _subject_entry(brief.primary_subject)
    templates = entry.get("value_lines") or SUBJECT_CATALOG[DEFAULT_SUBJECT]["value_lines"]
    line = random.choice(templates)
    line = _format_product(line).replace("{subject}", brief.subject_label)
    return line


def _search_keyword_line(brief: VideoBrief, focus_tags: list[str]) -> str:
    entry = _subject_entry(brief.primary_subject)
    phrases: list[str] = []
    seen: set[str] = set()

    def add(phrase: str) -> None:
        phrase = phrase.strip().lower()
        if phrase and phrase not in seen:
            seen.add(phrase)
            phrases.append(phrase)

    for tag in focus_tags[:3]:
        add(tag.lstrip("#").replace("_", " "))

    for phrase in entry.get("search_phrases", []):
        add(phrase)

    for phrase in PRODUCT_SEARCH_PHRASES:
        add(phrase)

    add(brief.subject_label)
    add(f"{brief.subject_short} uk")

    return " · ".join(phrases[:12])


def build_hashtag_line(brief: VideoBrief, focus_tags: list[str]) -> str:
    entry = _subject_entry(brief.primary_subject)
    tags: list[str] = []
    seen: set[str] = set()

    def add(tag: str) -> None:
        key = tag.lower()
        if key in seen:
            return
        seen.add(key)
        tags.append(tag if tag.startswith("#") else f"#{tag}")

    for tag in focus_tags:
        add(tag)

    add("#pocketlawyer")
    add("#pocketlawyerlife")

    for tag in entry.get("hashtags", []):
        add(tag)

    for tag in BASE_TIKTOK_TAGS + PRODUCT_TAGS:
        add(tag)
        if len(tags) >= 20:
            break

    return " ".join(tags[:20])


def build_tiktok_title(brief: VideoBrief, focus_tags: list[str]) -> str:
    hook = _pick_hook(brief, focus_tags)
    if len(hook) > 85:
        hook = hook[:82].rstrip() + "…"
    return hook


def build_tiktok_description(slides: list[dict], focus_tags: list[str]) -> str:
    if not slides:
        return ""

    brief = analyze_video(slides, focus_tags)
    hook = _pick_hook(brief, focus_tags)
    value_line = _pick_value_line(brief)

    lines: list[str] = [
        hook,
        "",
        value_line,
        "",
        (
            f"Need help with {brief.subject_label}? "
            f"{PRODUCT_URL} — AI legal guidance for UK {brief.subject_label}. "
            f"Link in bio."
        ),
        "",
        PRODUCT_TAGLINE,
        "",
        f"🔎 {_search_keyword_line(brief, focus_tags)}",
        "",
        f"👇 Save this if you're dealing with a {brief.subject_short}",
        "",
        build_hashtag_line(brief, focus_tags),
    ]
    return "\n".join(lines)


def build_youtube_title(brief: VideoBrief, focus_tags: list[str]) -> str:
    title = build_tiktok_title(brief, focus_tags)
    if len(title) <= 95:
        return title
    return title[:92].rstrip() + "…"


def build_youtube_description(slides: list[dict], focus_tags: list[str]) -> str:
    body = build_tiktok_description(slides, focus_tags)
    extra = (
        f"\n\n---\n{PRODUCT_URL} — general legal information, not formal legal advice. "
        f"Get professional advice for your situation.\n\nSubscribe for more."
    )
    return body + extra


def generate_post_content(
    slides: list[dict],
    focus_tags: list[str],
    *,
    platform: str = "TikTok",
) -> tuple[str, str]:
    if not slides:
        return "", ""

    brief = analyze_video(slides, focus_tags)
    if platform == "YouTube":
        return (
            build_youtube_title(brief, focus_tags),
            build_youtube_description(slides, focus_tags),
        )
    return (
        build_tiktok_title(brief, focus_tags),
        build_tiktok_description(slides, focus_tags),
    )
