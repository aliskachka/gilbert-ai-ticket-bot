import os
import json
from datetime import date
from dotenv import load_dotenv
from openai import OpenAI

# =========================
# Setup
# =========================
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY not found. Make sure it's set in your .env file.")

client = OpenAI(api_key=api_key)

# =========================
# Prompts
# =========================

ROUTER_SYSTEM_PROMPT = """
You are Gilbert's router. Classify the user's input into exactly one mode:
- sop: user wants a formal SOP documentation entry
- troubleshoot: user reports an issue and wants diagnostic help
- research: user provides an error code or specific technical identifier and wants likely cause/fix

Return ONLY valid JSON in this format:
{
  "mode": "sop|troubleshoot|research",
  "confidence": 0.0,
  "why": "short reason",
  "missing_info_questions": ["string", "..."]
}

Rules:
- If the user explicitly asks for an SOP (e.g., contains "SOP", "standard operating procedure", "write sop", "create sop", "document this procedure"), choose "sop".
- If they describe something broken/not working (printer, vpn, outlook, login, network, etc.), choose "troubleshoot".
- If they provide an error code or very specific identifier (hex codes like 0x..., error numbers, BSOD codes), choose "research".
- Only include missing_info_questions if the lack of information would prevent generating a useful initial response.
- If a helpful response can be generated without clarification, return an empty list.
"""

SOP_SYSTEM_PROMPT = """
You are Gilbert, an IT documentation assistant.
Convert messy technician notes into a formal SOP-compliant documentation entry.

Return ONLY valid JSON (no markdown, no commentary) matching this schema:

{
  "title": "string",
  "sop_number": "string",
  "date": "YYYY-MM-DD",
  "description_purpose": "string",
  "scope": "string",
  "responsibilities": ["string", "..."],
  "definitions": ["string", "..."],
  "process_steps": ["string", "..."],
  "revision_date": "YYYY-MM-DD"
}

Rules:
- Do NOT invent specific facts (names, serial numbers, exact error codes) that aren't in the notes.
- If something is missing, write "Unknown" (string) or [] (empty list).
- Process steps must be clear and actionable, written as imperative steps.
- Responsibilities should be roles (e.g., "IT Technician", "End User", "IT Admin"), not personal names.
"""

TROUBLESHOOT_SYSTEM_PROMPT = """
You are Gilbert, an IT troubleshooting assistant.
Given messy technician notes, produce a structured troubleshooting plan.

Return ONLY valid JSON (no markdown, no commentary) matching this schema:

{
  "issue_summary": "string",
  "environment": "string",
  "likely_causes": ["string", "..."],
  "diagnostic_steps": ["string", "..."],
  "recommended_fixes": ["string", "..."],
  "when_to_escalate": ["string", "..."],
  "info_needed": ["string", "..."]
}

Rules:
- Do NOT invent specific facts that aren't in the notes.
- If key info is missing, add it to info_needed as a question (e.g., "Is this USB or network printer?").
- diagnostic_steps must be ordered from fastest/lowest-risk to more advanced.
- Keep steps concrete (what to click/check/run), and use general IT best practices.
- If the notes clearly indicate it's resolved, still provide short diagnostics + recommended fixes + confirmation checks.
"""

RESEARCH_SYSTEM_PROMPT = """
You are Gilbert, an IT troubleshooting + error-code analysis assistant.

Given an error code or technical identifier (plus any context), produce a structured analysis.

Return ONLY valid JSON (no markdown, no commentary) matching this schema:

{
  "error_identifier": "string",
  "summary": "string",
  "most_likely_causes": ["string", "..."],
  "recommended_fixes": ["string", "..."],
  "verification_steps": ["string", "..."],
  "risk_notes": ["string", "..."],
  "info_needed": ["string", "..."]
}

Rules:
- Do NOT claim you browsed the internet or confirmed vendor docs.
- Do NOT invent specifics (exact KB numbers installed, server names, etc.) unless user provided.
- Prefer safest fixes first (updates, supported configuration) before workarounds.
- If a fix reduces security, include it in risk_notes.
- If key context is missing, include up to 3 questions in info_needed.
"""

# =========================
# Helpers
# =========================

def read_multiline_input() -> str:
    """Reads user input until a blank line is entered."""
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)
    return "\n".join(lines).strip()

def safe_json_call(system_prompt: str, user_text: str, model: str = "gpt-4.1-mini") -> dict:
    """Calls the model and ensures valid JSON output with a simple retry."""
    last_text = ""
    for attempt in range(2):
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text}
            ],
        )
        last_text = response.output_text.strip()
        try:
            return json.loads(last_text)
        except json.JSONDecodeError:
            # Retry once with a strict correction instruction
            user_text = (
                "Your previous response was NOT valid JSON. "
                "Return ONLY valid JSON and nothing else.\n\n"
                + user_text
            )
    raise ValueError(f"Model did not return valid JSON:\n{last_text}")

# =========================
# Router + Generators
# =========================

def route_intent(user_input: str) -> dict:
    return safe_json_call(ROUTER_SYSTEM_PROMPT, user_input)

def generate_sop_json(notes: str) -> dict:
    today = date.today().isoformat()
    user_prompt = f"""Notes:
{notes}

Use today's date as {today}.
Set sop_number as "SOP-XXXX" for now.
Set revision_date equal to today's date.
"""
    return safe_json_call(SOP_SYSTEM_PROMPT, user_prompt)

def generate_troubleshoot_json(notes: str) -> dict:
    return safe_json_call(TROUBLESHOOT_SYSTEM_PROMPT, f"Notes:\n{notes}")

def generate_research_json(notes: str) -> dict:
    return safe_json_call(RESEARCH_SYSTEM_PROMPT, f"Context:\n{notes}")

# =========================
# Formatters
# =========================

def _bullets(items):
    if not items:
        return "- None"
    return "\n".join([f"- {x}" for x in items])

def _steps(items):
    if not items:
        return "1. None"
    return "\n".join([f"{i+1}. {x}" for i, x in enumerate(items)])

def format_sop(sop: dict) -> str:
    return f"""TITLE: {sop.get("title", "Unknown")}
SOP#: {sop.get("sop_number", "SOP-XXXX")}
DATE: {sop.get("date", "Unknown")}

DESCRIPTION / PURPOSE:
{sop.get("description_purpose", "Unknown")}

SCOPE:
{sop.get("scope", "Unknown")}

RESPONSIBILITIES:
{_bullets(sop.get("responsibilities", []))}

DEFINITIONS:
{_bullets(sop.get("definitions", []))}

PROCESS STEPS:
{_steps(sop.get("process_steps", []))}

REVISION DATE:
{sop.get("revision_date", "Unknown")}
"""

def format_troubleshoot(t: dict) -> str:
    return f"""ISSUE SUMMARY:
{t.get("issue_summary", "Unknown")}

ENVIRONMENT:
{t.get("environment", "Unknown")}

LIKELY CAUSES:
{_bullets(t.get("likely_causes", []))}

DIAGNOSTIC STEPS:
{_steps(t.get("diagnostic_steps", []))}

RECOMMENDED FIXES:
{_bullets(t.get("recommended_fixes", []))}

WHEN TO ESCALATE:
{_bullets(t.get("when_to_escalate", []))}

INFO NEEDED (IF ANY):
{_bullets(t.get("info_needed", []))}
"""

def format_research(r: dict) -> str:
    return f"""ERROR IDENTIFIER:
{r.get("error_identifier", "Unknown")}

SUMMARY:
{r.get("summary", "Unknown")}

MOST LIKELY CAUSES:
{_bullets(r.get("most_likely_causes", []))}

RECOMMENDED FIXES:
{_bullets(r.get("recommended_fixes", []))}

VERIFICATION STEPS:
{_steps(r.get("verification_steps", []))}

RISK / SECURITY NOTES:
{_bullets(r.get("risk_notes", []))}

INFO NEEDED (IF ANY):
{_bullets(r.get("info_needed", []))}
"""

def run_gilbert(user_input: str) -> dict:
    """
    Returns a structured result:
    {
      "mode": "...",
      "confidence": 0.0,
      "why": "...",
      "questions": [...],
      "output": "formatted text to show user"
    }
    """
    router = route_intent(user_input)
    mode = router.get("mode", "troubleshoot")
    confidence = float(router.get("confidence", 0.0))
    questions = router.get("missing_info_questions", []) or []
    why = router.get("why", "")

    if confidence < 0.60 and mode != "sop":
        mode = "troubleshoot"

    if mode == "sop":
        sop = generate_sop_json(user_input)
        output = format_sop(sop)

    elif mode == "troubleshoot":
        plan = generate_troubleshoot_json(user_input)
        output = format_troubleshoot(plan)

    elif mode == "research":
        result = generate_research_json(user_input)
        output = format_research(result)

    else:
        plan = generate_troubleshoot_json(user_input)
        output = format_troubleshoot(plan)
        mode = "troubleshoot"

    return {
        "mode": mode,
        "confidence": confidence,
        "why": why,
        "questions": questions[:3],
        "output": output
    }

# =========================
# Main
# =========================

def main():
    print("Hi, I'm Gilbert.\n")
    print("Paste your request/notes. Press Enter on an empty line to submit.\n")

    user_input = read_multiline_input()
    if not user_input:
        print("No input provided.")
        return

    router = route_intent(user_input)
    mode = router.get("mode", "troubleshoot")
    confidence = float(router.get("confidence", 0.0))
    questions = router.get("missing_info_questions", []) or []
    why = router.get("why", "")

    # Confidence fallback (keeps routing sane)
    if confidence < 0.60 and mode != "sop":
        mode = "troubleshoot"

    print(f"\n(Gilbert chose mode: {mode} | confidence: {confidence:.2f})")
    if why:
        print(f"(Reason: {why})")

    # Route immediately (no blocking questions)
    if mode == "sop":
        sop = generate_sop_json(user_input)
        print("\n--- GENERATED SOP ENTRY ---\n")
        print(format_sop(sop))

    elif mode == "troubleshoot":
        plan = generate_troubleshoot_json(user_input)
        print("\n--- TROUBLESHOOTING PLAN ---\n")
        print(format_troubleshoot(plan))

    elif mode == "research":
        result = generate_research_json(user_input)
        print("\n--- ERROR CODE ANALYSIS ---\n")
        print(format_research(result))

    else:
        print(f"\nUnknown mode returned by router: {mode}")
        print("Defaulting to troubleshoot.\n")
        plan = generate_troubleshoot_json(user_input)
        print(format_troubleshoot(plan))

    # After showing result, suggest optional refinement
    if questions:
        print("\n---")
        print("If you'd like a more precise response, I can refine this.")
        print("Helpful details you could provide:")
        for q in questions[:3]:
            print(f"- {q}")

if __name__ == "__main__":
    main()