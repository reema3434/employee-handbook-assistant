"""
tools.py - Session 1: the tool registry.

A tool is a normal Python function that the agent may ask us to run. The LLM cannot run
code; it can only write a request such as

    {"tool": "calculator", "args": {"expression": "50 * 3"}}

The registry (TOOLS) lists every tool with a description and its arguments, so we can
  1. tell the LLM which tools exist   -> describe_tools()
  2. check each request before running it -> validate_call()
  3. run it                           -> run_tool()

Tools here: search_docs (Session 3 as a tool), calculator and get_deadline. The shared
conversation loop lives in agent.py and calls the registry helpers defined here.
"""
import ast
import csv
import operator
from datetime import date, datetime

import answer
import config
import rag


# ---------------------------------------------------------------- tool 1: document search
def search_docs(query):
    """Search the documents (the index from Session 3) and return the best chunks, labelled."""
    hits = [hit for hit in rag.search(rag.get_store(), query) if hit["score"] >= config.MIN_SCORE]
    if not hits:
        return "No matching documents."
    return answer.format_sources(hits)


# ---------------------------------------------------------------- tool 2: calculator
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def calculator(expression):
    """Work out an arithmetic expression such as '12 * (3 + 4)'.
    We never use eval(): it would let the LLM run any Python code it likes."""

    def evaluate(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("exponent too large")
            return OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError(f"'{ast.unparse(node)}' is not allowed; use numbers and + - * / ** ( )")

    result = evaluate(ast.parse(expression, mode="eval").body)
    return round(result, 6) if isinstance(result, float) else result


# ---------------------------------------------------------------- tool 3: deadline lookup
def load_deadlines():
    """Read data/deadlines.csv (config.DEADLINES_FILE): {name: row}, each row with 'date' and 'note'."""
    with open(config.DEADLINES_FILE, encoding="utf-8") as f:
        return {row["name"]: row for row in csv.DictReader(f)}


def find_deadline(name, deadlines):
    """The deadline called `name`, ignoring upper/lower case ("final exams begin" finds
    "Final exams begin"), or None if there is none."""
    for known in deadlines:
        if known.lower() == name.strip().lower():
            return known
    return None


def parse_date(text):
    """Read a date written as YYYY-MM-DD, e.g. 2026-11-26."""
    return datetime.strptime(text, "%Y-%m-%d").date()


def get_deadline(name):
    """Find a deadline by name and say how many days are left."""
    deadlines = load_deadlines()
    found = find_deadline(name, deadlines)
    if found is None:
        return f"No deadline called '{name}'."
    row = deadlines[found]
    try:
        day = parse_date(row["date"])
    except ValueError:
        return f"The date of '{found}' in deadlines.csv is not a valid YYYY-MM-DD date."
    days_left = (day - date.today()).days
    note = f" {row['note']}." if row.get("note") else ""
    return f"{row['name']}: {day:%A %d %B %Y} ({days_left} days from today).{note}"


# ---------------------------------------------------------------- the registry
def calculate_leave_balance(completed_months, used_days):
    if completed_months < 0 or used_days < 0:
        return "Months and used days must be zero or greater."

    earned_days = completed_months * 2
    return {
        "earned_days": earned_days,
        "used_days": used_days,
        "remaining_days": earned_days - used_days,
    }


def find_hr_contact(topic):
    contacts = {
        "leave": "People Operations",
        "schedule": "Direct manager",
        "payroll": "Payroll",
    }
    return contacts.get(
        topic.strip().lower(),
        "The handbook does not list a contact for this topic.",
    )



def describe_registry(registry):
    """Describe any registry with the standard tool metadata shape."""
    lines = []
    for name, tool in registry.items():
        args = ", ".join(f"{arg}: {kind.__name__}" for arg, kind in tool["args"].items())
        lines.append(f"- {name}({args}): {tool['description']}")
    return "\n".join(lines)


def calculate_leave_balance(completed_months, used_days):
    """Calculate leave balance using the demo company policy."""
    if completed_months < 0 or used_days < 0:
        return "Months and used days must be zero or greater."

    earned_days = completed_months * 2
    return {
        "earned_days": earned_days,
        "used_days": used_days,
        "remaining_days": earned_days - used_days,
    }


def find_hr_contact(topic):
    """Find the team responsible for an employee's question."""
    contacts = {
        "leave": "People Operations",
        "schedule": "Direct manager",
        "payroll": "Payroll",
    }
    return contacts.get(
        topic.strip().lower(),
        "The handbook does not list a contact for this topic.",
    )

TOOLS = {
    "search_docs": {
        "function": search_docs,
        "description": "Search the documents. Returns the most relevant passages, each labelled with its source.",
        "args": {"query": str},
    },
    "calculator": {
        "function": calculator,
        "description": "Work out an arithmetic expression, e.g. '12 * (3 + 4)'.",
        "args": {"expression": str},
    },
    "get_deadline": {
        "function": get_deadline,
        "description": "Look up the date of a named deadline or event, and how many days are left.",
        "args": {"name": str},
    },
    "calculate_leave_balance": {
        "function": calculate_leave_balance,
        "description": "Calculate the remaining annual leave balance in days.",
        "args": {"completed_months": int, "used_days": int},
    },
    "find_hr_contact": {
        "function": find_hr_contact,
        "description": "Find who to contact. Use leave, schedule, or payroll as the topic.",
        "args": {"topic": str},
    },
}

def describe_tools():
    """Describe the Q&A agent's tools for its system prompt."""
    return describe_registry(TOOLS)


def validate_call(call):
    """Check a tool call from the LLM before we run it.
    Returns None when it is fine, or an error message the LLM can read and fix."""
    # TODO (Session 1): check the tool name, that args is a dict, and that the arguments match TOOLS
    return None  # no checks yet: every call is accepted


def run_tool(call):
    """Run one (already validated) tool call. Errors inside the tool come back as text,
    so the agent can read them instead of crashing."""
    tool = TOOLS[call["tool"]]
    try:
        return str(tool["function"](**call["args"]))
    except Exception as e:
        return f"Error from {call['tool']}: {e}"
