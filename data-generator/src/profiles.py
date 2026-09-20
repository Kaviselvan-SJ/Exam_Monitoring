import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List


def generate_event_id(rng: random.Random) -> str:
    """Generate a reproducible event ID based on the Random instance."""
    hex_str = f"{rng.getrandbits(48):012x}"
    return f"EVT-{hex_str}"



def generate_normal_session(
    session_id: str,
    student_id: str,
    start_time: datetime,
    rng: random.Random,
    num_events: int = 40,
) -> List[Dict[str, Any]]:
    """Generate events for a NORMAL coding session.
    
    Pattern:
    - Process launch (IDE)
    - Frequent file modifications & window focus on IDE
    - Low context switching, minimal external browser usage, minimal copy/paste
    """
    events = []
    curr_time = start_time

    # 1. Process Start (IDE)
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "PROCESS_START",
        "source": "process_monitor",
        "data": {"process_name": "Code.exe", "pid": rng.randint(1000, 9000)},
    })

    # 2. Window Active (VS Code)
    curr_time += timedelta(seconds=rng.uniform(1.0, 3.0))
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor",
        "data": {"window_title": "Visual Studio Code - main.py", "process_name": "Code.exe"},
    })

    # 3. Coding loop: file modifies and internal window actions
    filenames = ["main.py", "utils.py", "solution.py", "test_solution.py"]
    for _ in range(num_events - 2):
        curr_time += timedelta(seconds=rng.uniform(5.0, 30.0))
        fname = rng.choice(filenames)
        
        # 90% File modify, 10% Window active internal switch
        if rng.random() < 0.90:
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "FILE_MODIFY",
                "source": "file_monitor",
                "data": {"filename": fname, "relative_path": f"src/{fname}", "extension": ".py"},
            })
        else:
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "WINDOW_ACTIVE",
                "source": "window_monitor",
                "data": {"window_title": f"Visual Studio Code - {fname}", "process_name": "Code.exe"},
            })

    return events


def generate_normal_with_reference_session(
    session_id: str,
    student_id: str,
    start_time: datetime,
    rng: random.Random,
    num_events: int = 45,
) -> List[Dict[str, Any]]:
    """Generate events for a NORMAL_WITH_REFERENCE coding session.
    
    Pattern:
    - IDE coding interspersed with legitimate browser documentation reference lookups
    - Moderate window focus switches between IDE and browser (Python docs / StackOverflow)
    - Occasional search queries and reference snippet copies
    """
    events = []
    curr_time = start_time

    # Process Start (IDE)
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "PROCESS_START",
        "source": "process_monitor",
        "data": {"process_name": "pycharm64.exe", "pid": rng.randint(1000, 9000)},
    })

    # Window Active IDE
    curr_time += timedelta(seconds=rng.uniform(1.0, 3.0))
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor",
        "data": {"window_title": "PyCharm - exam_solution.py", "process_name": "pycharm64.exe"},
    })

    ref_sites = [
        ("docs.python.org", "Python 3 Documentation - List Methods"),
        ("stackoverflow.com", "How to sort a dictionary by value in Python - Stack Overflow"),
        ("geeksforgeeks.org", "Binary Search Tree in Python"),
    ]

    for i in range(num_events - 2):
        curr_time += timedelta(seconds=rng.uniform(4.0, 25.0))
        
        # Every ~6th event: Switch to browser documentation reference
        if i % 8 == 0:
            domain, page_title = rng.choice(ref_sites)
            # 1. Switch to Browser
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "WINDOW_ACTIVE",
                "source": "window_monitor",
                "data": {"window_title": f"{page_title} - Google Chrome", "process_name": "chrome.exe"},
            })
            # 2. Search query or external site visit
            curr_time += timedelta(seconds=rng.uniform(2.0, 6.0))
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "EXTERNAL_SITE_VISIT",
                "source": "browser_extension",
                "data": {"domain": domain, "url": f"https://{domain}/article", "duration_seconds": rng.uniform(10.0, 45.0)},
            })
            # 3. Optional copy reference snippet
            if rng.random() < 0.5:
                curr_time += timedelta(seconds=rng.uniform(2.0, 5.0))
                events.append({
                    "event_id": generate_event_id(rng),
                    "timestamp": curr_time.isoformat(),
                    "student_id": student_id,
                    "session_id": session_id,
                    "event_type": "CLIPBOARD_COPY",
                    "source": "clipboard_monitor",
                    "data": {"content_type": "unicode_text", "content_length": rng.randint(20, 80), "text_content": "def binary_search(arr, target):"},
                })
            # 4. Return focus to IDE
            curr_time += timedelta(seconds=rng.uniform(3.0, 8.0))
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "WINDOW_ACTIVE",
                "source": "window_monitor",
                "data": {"window_title": "PyCharm - exam_solution.py", "process_name": "pycharm64.exe"},
            })
        else:
            events.append({
                "event_id": generate_event_id(rng),
                "timestamp": curr_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "event_type": "FILE_MODIFY",
                "source": "file_monitor",
                "data": {"filename": "exam_solution.py", "relative_path": "exam_solution.py", "extension": ".py"},
            })

    return events


def generate_suspicious_session(
    session_id: str,
    student_id: str,
    start_time: datetime,
    rng: random.Random,
    num_events: int = 50,
) -> List[Dict[str, Any]]:
    """Generate events for a SUSPICIOUS session.
    
    Pattern:
    - Rapid window context switching between IDE and web solution search engines
    - Frequent searches for full problem code solutions
    - High frequency of copy -> paste (< 3s gap) -> immediate file modify
    """
    events = []
    curr_time = start_time

    # Process Start (IDE)
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "PROCESS_START",
        "source": "process_monitor",
        "data": {"process_name": "Code.exe", "pid": rng.randint(1000, 9000)},
    })

    search_queries = [
        "python exam question 3 complete solution github",
        "leetcode binary tree path sum python solution copy paste",
        "chegg answers python student assignment solver",
    ]

    for i in range(12):
        curr_time += timedelta(seconds=rng.uniform(2.0, 10.0))

        # 1. Rapid switch to Browser
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor",
            "data": {"window_title": "Google Search - solution code - Chrome", "process_name": "chrome.exe"},
        })

        # 2. Search Query
        curr_time += timedelta(seconds=rng.uniform(1.0, 3.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "SEARCH_QUERY",
            "source": "browser_extension",
            "data": {"query": rng.choice(search_queries)},
        })

        # 3. Copy Code Solution
        curr_time += timedelta(seconds=rng.uniform(1.0, 4.0))
        copied_code = "class Solution:\n    def maxPathSum(self, root: Optional[TreeNode]) -> int:\n        pass"
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "CLIPBOARD_COPY",
            "source": "clipboard_monitor",
            "data": {"content_type": "unicode_text", "content_length": len(copied_code), "text_content": copied_code},
        })

        # 4. Rapid Switch back to IDE
        curr_time += timedelta(seconds=rng.uniform(0.5, 2.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor",
            "data": {"window_title": "Visual Studio Code - solution.py", "process_name": "Code.exe"},
        })

        # 5. Rapid Paste into IDE (< 2 seconds after copy)
        curr_time += timedelta(seconds=rng.uniform(0.5, 1.5))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "CLIPBOARD_PASTE",
            "source": "clipboard_monitor",
            "data": {"content_type": "unicode_text", "content_length": len(copied_code), "text_content": copied_code},
        })

        # 6. Immediate File Modify
        curr_time += timedelta(seconds=rng.uniform(0.5, 2.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "FILE_MODIFY",
            "source": "file_monitor",
            "data": {"filename": "solution.py", "relative_path": "solution.py", "extension": ".py"},
        })

    return events


def generate_ai_assisted_session(
    session_id: str,
    student_id: str,
    start_time: datetime,
    rng: random.Random,
    num_events: int = 50,
) -> List[Dict[str, Any]]:
    """Generate events for an AI_ASSISTED session.
    
    Pattern:
    - Interaction with AI assistants (ChatGPT, Claude, GitHub Copilot Chat, Perplexity)
    - Prompt search / query to AI tool
    - Copy generated code block from AI site
    - Focus switch to IDE -> Paste code -> Immediate file modification
    """
    events = []
    curr_time = start_time

    # Process Start (IDE)
    events.append({
        "event_id": generate_event_id(rng),
        "timestamp": curr_time.isoformat(),
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "PROCESS_START",
        "source": "process_monitor",
        "data": {"process_name": "Code.exe", "pid": rng.randint(1000, 9000)},
    })

    ai_domains = [
        ("chatgpt.com", "ChatGPT - Write python function for exam task 2"),
        ("claude.ai", "Claude - Solve recursive graph traversal in python"),
        ("perplexity.ai", "Perplexity - Complete code for python question"),
    ]

    for i in range(10):
        domain, window_title = rng.choice(ai_domains)
        curr_time += timedelta(seconds=rng.uniform(3.0, 12.0))

        # 1. Switch focus to AI tool website
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor",
            "data": {"window_title": f"{window_title} - Chrome", "process_name": "chrome.exe"},
        })

        # 2. External Site Visit AI domain
        curr_time += timedelta(seconds=rng.uniform(1.0, 3.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "EXTERNAL_SITE_VISIT",
            "source": "browser_extension",
            "data": {"domain": domain, "url": f"https://{domain}/c/123", "duration_seconds": rng.uniform(15.0, 60.0)},
        })

        # 3. Copy AI generated code snippet
        curr_time += timedelta(seconds=rng.uniform(2.0, 5.0))
        ai_generated_code = "def solve_exam_task(matrix):\n    # Generated by AI Assistant\n    return [row[::-1] for row in matrix]"
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "CLIPBOARD_COPY",
            "source": "clipboard_monitor",
            "data": {"content_type": "unicode_text", "content_length": len(ai_generated_code), "text_content": ai_generated_code},
        })

        # 4. Focus switch to IDE
        curr_time += timedelta(seconds=rng.uniform(1.0, 3.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor",
            "data": {"window_title": "Visual Studio Code - main.py", "process_name": "Code.exe"},
        })

        # 5. Paste AI code into IDE
        curr_time += timedelta(seconds=rng.uniform(0.5, 2.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "CLIPBOARD_PASTE",
            "source": "clipboard_monitor",
            "data": {"content_type": "unicode_text", "content_length": len(ai_generated_code), "text_content": ai_generated_code},
        })

        # 6. File modify immediately after AI paste
        curr_time += timedelta(seconds=rng.uniform(0.5, 2.0))
        events.append({
            "event_id": generate_event_id(rng),
            "timestamp": curr_time.isoformat(),
            "student_id": student_id,
            "session_id": session_id,
            "event_type": "FILE_MODIFY",
            "source": "file_monitor",
            "data": {"filename": "main.py", "relative_path": "src/main.py", "extension": ".py"},
        })

    return events
