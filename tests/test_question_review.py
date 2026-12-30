"""Pure offline checks for task relevance and clipboard context."""
from services.code_review import review_copies
from utils.evidence import evidence_metadata

QUESTION = "Given an array nums, return indices of two numbers that add up to target."
CODE = """def twoSum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return [seen[need], i]
        seen[x] = i"""


def event(kind, source, second, **data):
    return dict(event_id=str(second), timestamp=f"2026-12-01T10:00:{second:02d}+00:00",
                event_type=kind, source=source, data=data)


def copy(text=CODE, **data):
    return event("CLIPBOARD_COPY", "clipboard_monitor", 30, clipboard_excerpt=text,
                 content_length=len(text), **data)


def check(rows, question=QUESTION, reference=None):
    return review_copies(rows, question, ["Notepad.exe"], reference, set())


def test_question_and_owner():
    row = copy(clipboard_owner="notepad.exe")
    result, = check([row])
    assert result["rank"] == 2 and "Two Sum" in result["finding"]
    assert result["owner_recorded"] and result["restricted"]
    assert "notepad.exe" in result["source"] and "seen" not in str(result)
    assert check([row], reference=CODE)[0]["rank"] == 3
    assert check([row], question="Reverse a linked list")[0]["rank"] == 0
    assert check([row], question=None)[0]["rank"] == 0
    assert check([row], question=QUESTION + " starter code " + CODE)[0]["rank"] == 0


def test_incomplete_or_missing():
    assert check([copy("")]) == []
    assert check([copy(CODE + " [REDACTED_CREDENTIAL]")]) == []
    item, = check([copy(text_truncated=True)], reference=CODE)
    assert item["rank"] != 3 and "Partial" in item["finding"]
    assert check([copy("def subtract(a, b):\n    return a - b")])[0]["rank"] == 0


def test_context_is_not_ownership():
    window = event("WINDOW_ACTIVE", "window_monitor", 28, process_name="chrome.exe")
    page = event("DOMAIN_VISIT", "browser_extension", 29, domain="example.org")
    result, = check([window, page, copy()])
    assert "example.org" in result["source"] and not result["owner_recorded"]
    assert result["ids"] == ["30", "28", "29"]
    result, = check([window, page, copy(clipboard_owner="Code.exe")])
    assert result["ids"] == ["30"] and "example.org" not in result["source"]
    result, = check([event("WINDOW_ACTIVE", "window_monitor", 1, process_name="Notepad.exe"), copy()])
    assert result["context"] == "unknown" and not result["restricted"]


def test_source_opt_in():
    data = dict(content_type="text", clipboard_excerpt=CODE, clipboard_owner="Notepad.exe")
    assert "clipboard_owner" not in evidence_metadata("CLIPBOARD_COPY", data)
    assert evidence_metadata("CLIPBOARD_COPY", data, include_clipboard_text=True)["clipboard_owner"] == "Notepad.exe"
    data["clipboard_owner"] = "C:/private/name.exe"
    assert "clipboard_owner" not in evidence_metadata("CLIPBOARD_COPY", data, include_clipboard_text=True)
