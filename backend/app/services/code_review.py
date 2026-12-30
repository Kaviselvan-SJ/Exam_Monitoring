"""Static clipboard analysis. Never execute student code or include it in review payloads."""
from datetime import datetime
import re


CODE = re.compile(
    r"\b(?:def|class|function|fun|func|void|int|float|double|public|private|const|let|var|return|import|from|"
    r"for|while|if|else|printf|print|cout|select|insert|create)\b|#include|=>|:=|==|!=|\w+\s*\([^()\n]*\)"
    r"|[a-z_]\w*\s*=[^=]", re.I
)


def normalized(text):
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def code_excerpt(row):
    data = row["data"]
    if row["event_type"] != "CLIPBOARD_COPY" or row["source"] != "clipboard_monitor":
        return ""
    text = normalized(data.get("clipboard_excerpt") or "")
    if len(text) < 32 or "[REDACTED_CREDENTIAL]" in text:
        return ""
    if not re.search(r"[(){};=]|:\s*\n", text) or len(CODE.findall(text)) < 2:
        return ""
    return text


def complete_excerpt(data):
    text = data.get("clipboard_excerpt") or ""
    length = data.get("content_length", data.get("text_length", 0))
    if (data.get("text_truncated") or "[REDACTED_CREDENTIAL]" in text
            or not isinstance(length, int) or length > len(text)):
        return ""
    return normalized(text)


# Fixed vocabulary only. Neither identifiers nor literals leave the local comparison.
OPERATIONS = (
    ("iteration", r"\b(?:for|while|foreach|map|reduce)\b"),
    ("indexed access", r"\w\s*\[[^\]]+\]"),
    ("key lookup", r"\b(?:containskey|find|get|has)\s*\(|\bif\b[^\n:]*\bin\s+\w+"),
    ("subtraction", r"\w\s*-\s*\w"),
    ("addition", r"\w\s*\+\s*\w"),
    ("remainder", r"%"),
    ("comparison", r"==|!=|[<>]=?"),
    ("sorting", r"\b(?:sort|sorted|qsort)\s*\("),
    ("reversal", r"\breverse\s*\(|::\s*-1"),
    ("maximum", r"\bmax(?:_element)?\s*\("),
    ("minimum", r"\bmin(?:_element)?\s*\("),
    ("sum", r"\b(?:sum|accumulate)\s*\(|\+="),
    ("frequency count", r"\b(?:counter|count|frequency)\s*\("),
    ("unique values", r"\b(?:set|hashset|unordered_set)\s*[(<]"),
    ("stack removal", r"\.pop\s*\("),
    ("queue removal", r"\.(?:popleft|dequeue|poll)\s*\("),
    ("output", r"\b(?:return|print|printf|cout|println)\b"),
)
TASK_OPERATIONS = {
    "sorting": r"sort(?:ing|ed)?|ascending|descending",
    "reversal": r"revers(?:e|ing|ed)",
    "maximum": r"max(?:imum)?|largest|greatest",
    "minimum": r"min(?:imum)?|smallest|least",
    "sum": r"sum|total|add",
    "frequency count": r"count|frequency|occurrences",
    "unique values": r"unique|distinct|duplicates",
    "stack removal": r"stack|dfs",
    "queue removal": r"queue|bfs",
}
NON_LOGIC = re.compile(r"""#.*|//.*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""")
GENERIC = set("return print array integers integer number numbers given input output example "
              "answer write program function string solution using find values list true false "
              "from with that this have each your should must only where which element elements".split())


def terms(text):
    split = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return set(re.findall(r"[a-z]{4,}", split.lower())) - GENERIC


def compare(question, code, exact, body, ops):
    if exact:
        return 3, "Exact match to the faculty reference. Verify that the reference is an answer for this task."
    if not question:
        return 0, "No question was supplied for comparison."
    if " ".join(code.split()) in " ".join(question.split()):
        return 0, "This text already appears in the question or its examples."
    overlap = len(terms(question) & terms(body))
    task = question.lower()
    pair_task = (re.search(r"\btwo\s*sum\b", task) or
                 ("target" in task and re.search(r"\b(?:indices|indexes|pair)\b", task)
                  and re.search(r"\b(?:sum|add)\b", task)))
    pair_result = re.search(r"\breturn\s*(?:new\s+\w+\s*\[\]\s*)?[\[({][^;\n]*,", body)
    complement = re.search(r"\btarget\s*-\s*\w", body) and "key lookup" in ops
    brute_force = re.search(r"\w+\s*\[\w+\]\s*\+\s*\w+\s*\[\w+\]\s*==\s*target\b", body)
    if pair_task and pair_result and "iteration" in ops and (complement or brute_force):
        method = "a target complement lookup" if complement else "a pair-sum comparison"
        return 2, f"Possible Two Sum answer. The excerpt shows iteration, {method} and a pair return."
    if re.search(r"\bpalindrome\b", task) and "reversal" in ops and "comparison" in ops:
        return 2, "Possible palindrome answer. The excerpt combines reversal and comparison."
    if re.search(r"\b(?:even|odd)\b", task) and re.search(r"%\s*2\b", body) and "output" in ops:
        return 2, "Possible parity solution. The excerpt checks a remainder modulo two and produces output."
    aligned = [op for op in ops if op in TASK_OPERATIONS and
               re.search(r"\b(?:" + TASK_OPERATIONS[op] + r")\b", task)]
    if aligned and "output" in ops:
        return 1, f"Relevant operations with output ({', '.join(aligned)}). Full solution unverified."
    if overlap >= 2 and "output" in ops:
        return 1, f"Possible task overlap. {overlap} distinct question terms occur in code with output."
    return 0, "No clear answer match from static checks. The relationship remains uncertain."


def app_name(value):
    return value.strip().lower().removesuffix(".exe") if isinstance(value, str) else ""


def review_copies(events, question, blocked_apps, reference, shared_ids):
    """Use the whole ordered snapshot, then select the strongest examples for citation."""

    reference = normalized(reference or "")
    blocked = {app_name(app) for app in blocked_apps or []} - {""}
    window = page = None
    results = []
    for event in events:
        kind, data = event["event_type"], event["data"]
        if kind == "WINDOW_ACTIVE" and event["source"] == "window_monitor":
            window = event
        elif event["source"] == "browser_extension" and kind in (
                "DOMAIN_VISIT", "SEARCH", "AI_TOOL_INTERACTION", "BLOCKED_WEBSITE_ACCESS"):
            page = event
        if kind != "CLIPBOARD_COPY" or event["source"] != "clipboard_monitor":
            continue
        full = complete_excerpt(data)
        exact = bool(reference and reference == full)
        code = code_excerpt(event) or (full if exact else "")
        if not code:
            continue
        when = datetime.fromisoformat(event["timestamp"])
        def recent(row):
            return row and 0 <= (when - datetime.fromisoformat(row["timestamp"])).total_seconds() <= 15

        # Ignore comments and quoted strings as evidence of an algorithm.
        body = NON_LOGIC.sub(" ", code).lower()
        ops = [name for name, pattern in OPERATIONS if re.search(pattern, body)]
        rank, finding = compare(question, code, exact, body, ops)
        if not full:
            finding += " Partial excerpt only."
        if event["event_id"] in shared_ids:
            finding += " Another participant has the same complete excerpt. Direction is unknown."
        ids = [event["event_id"]]
        owner = data.get("clipboard_owner")
        app = app_name(owner)
        if owner:
            source = f"Windows clipboard owner: {owner}."
        elif recent(window) and app_name(window["data"].get("process_name")) not in ("", "unknown"):
            process = window["data"]["process_name"]
            app = app_name(process)
            source = f"Source unknown. Recent foreground app: {process[:100]} (within 15 seconds)."
            ids.append(window["event_id"])
        else:
            source = "Source unknown. No clipboard owner or recent foreground app was recorded."
        context = "unknown"
        if app:
            context = "other app"
        if app in {"notepad", "notepad++", "onenote", "onenoteim", "sticky notes", "microsoft.notes", "obsidian"}:
            context = "notes or text editor"
        elif app in {"chrome", "firefox", "msedge", "brave", "opera", "vivaldi"}:
            context = "browser"
            if recent(page):
                domain = page["data"].get("domain")
                if isinstance(domain, str) and re.fullmatch(r"[a-zA-Z0-9.-]{1,253}", domain):
                    source += f" Recent browser event at {domain}. The specific page of origin is unverified."
                    ids.append(page["event_id"])
        if app in blocked:
            source += " This app is on the exam restriction list."
        results.append(dict(rank=rank, finding=finding, source=source, ids=ids, operations=ops,
                            context=context, owner_recorded=bool(owner), restricted=app in blocked))
    return sorted(results, key=lambda r: (r["rank"], r["restricted"], r["owner_recorded"]), reverse=True)
