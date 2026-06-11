"""Tests for TikTok description generation."""

from tiktok_description import (
    analyze_video,
    build_tiktok_description,
    detect_primary_subject,
    format_slide_preview,
    generate_post_content,
    parse_focus_tags,
    PRODUCT_URL,
)


def test_parse_focus_tags():
    assert parse_focus_tags("#parkingfine #pcn #pocketlawyer") == [
        "#parkingfine",
        "#pcn",
        "#pocketlawyer",
    ]


def test_detect_parking_subject():
    text = "Got a council PCN parking fine in the post? Here is what to do."
    assert detect_primary_subject(text, []) == "parking_fines"
    assert detect_primary_subject("random text", ["#parkingfine"]) == "parking_fines"


def test_parking_video_promotes_pocketlawyer():
    slides = [
        {
            "group": 1,
            "slide": 1,
            "parts": ["Got a parking ticket from the council?"],
            "combined": "Got a parking ticket from the council?",
        },
        {
            "group": 1,
            "slide": 2,
            "parts": ["Private car park fines work differently."],
            "combined": "Private car park fines work differently.",
        },
        {
            "group": 1,
            "slide": 3,
            "parts": ["On the next screen you load a previous chat"],
            "combined": "On the next screen you load a previous chat",
        },
    ]
    focus = ["#pocketlawyer", "#parkingfine", "#pcn"]
    description = build_tiktok_description(slides, focus)
    brief = analyze_video(slides, focus)

    assert brief.primary_subject == "parking_fines"
    assert PRODUCT_URL in description
    assert "pocketlawyer" in description.lower()
    assert "parking" in description.lower()
    assert "next screen" not in description.lower()
    assert "#parkingfine" in description or "#pcn" in description


def test_lawyer_cost_still_works():
    slides = [
        {
            "group": 1,
            "slide": 1,
            "parts": ["Lawyers charge £400 an hour for legal advice"],
            "combined": "Lawyers charge £400 an hour for legal advice",
        },
    ]
    title, description = generate_post_content(slides, ["#pocketlawyer"])
    assert PRODUCT_URL in description
    assert title or description


def test_format_slide_preview():
    slides = [{"group": 1, "slide": 1, "parts": ["Hello"], "combined": "Hello"}]
    assert "Group 1" in format_slide_preview(slides)
