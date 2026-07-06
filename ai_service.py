"""
ai_service.py
New module that uses your existing GeminiFunctions (from gemini_api.py) to perform
specialized contract analysis and return the exact JSON structure required.
Strong prompt engineering ensures high-quality, structured output focused on
practical risks for freelancers, employees, students, and small businesses.
"""

import json
import logging
from gemini_api import GeminiFunctions

logger = logging.getLogger("AIService")

# Singleton AI client (reuses your class)
_ai_client = None

def get_ai_client() -> GeminiFunctions:
    global _ai_client
    if _ai_client is None:
        _ai_client = GeminiFunctions()
    return _ai_client


async def analyze_contract(extracted_text: str) -> dict:
    """
    Main function called by app.py
    Sends a carefully crafted prompt to your Gemini (or Groq fallback) and
    parses the response into the required JSON schema.
    """
    if not extracted_text or len(extracted_text.strip()) < 100:
        return {
            "summary": "The uploaded document appears to be empty or contains very little readable text after OCR.",
            "risk_score": "High",
            "payment_terms": [],
            "late_fees": [],
            "termination": [],
            "renewal": [],
            "liability": [],
            "missing_signatures": ["Document may be missing key sections or be unreadable."],
            "red_flags": ["Unable to perform full analysis due to insufficient content."],
            "five_things_before_signing": [
                "The document could not be properly read — do not sign until you obtain a clear, complete version.",
                "Verify the document is not corrupted or password-protected.",
                "Always request a clean PDF with all pages and text visible before signing anything.",
                "Consider having any legal document reviewed by a human lawyer if the AI cannot parse it.",
                "Never sign a contract you cannot fully read and understand."
            ]
        }

    client = get_ai_client()

    # === EXPERT PROMPT - tuned for the exact output schema and your target users ===
    prompt = f"""You are a senior contract lawyer AI with 15+ years experience advising freelancers, employees, interns, startup founders, and small business owners.

Your job is to analyze the contract below and return ONLY a valid JSON object (no markdown, no extra text, no code fences) with exactly these keys:

{{
  "summary": "2-3 sentence plain-English summary of the contract purpose, parties, duration, and what the signee is agreeing to.",
  "risk_score": "Low | Medium | High — overall risk to the person signing (employee/freelancer side). Consider one-sided terms, missing protections, financial exposure, auto-lock-ins.",
  "payment_terms": ["bullet list of all payment amounts, schedules, methods, invoicing rules, late payment consequences mentioned"],
  "late_fees": ["any late fees, interest rates, penalties for delayed payment"],
  "termination": ["how either party can end the contract, notice periods, termination for cause vs convenience, survival clauses"],
  "renewal": ["auto-renewal clauses, notice required to opt out, what happens if you miss the deadline"],
  "liability": ["liability caps, exclusions, indemnification requirements, who bears what risk"],
  "missing_signatures": ["mentions of signatures, dates, witnesses, or blank fields that still need to be filled. Also note if signature block looks incomplete"],
  "red_flags": ["specific risky, unfair, vague, one-sided, hidden, or suspicious clauses. Quote key phrases when helpful. Include anything that could trap the signee financially or legally"],
  "five_things_before_signing": ["EXACTLY 5 short, practical, actionable warnings — the most important things a normal person must notice BEFORE signing. Focus on money, time, legal exposure, hidden obligations, exit difficulty. Start each with a strong verb or 'Watch out for...' / 'You may be locked into...' style. Make them scannable and useful."]
}}

Contract document (Markdown with OCR/tables/figures):
{extracted_text[:12000]}   # trim if extremely long to stay within context

STRICT RULES:
- Output ONLY the JSON. Nothing before or after.
- Use empty arrays [] for any category with zero findings.
- Be specific and quote actual language from the document where possible.
- For five_things_before_signing prioritize the biggest practical gotchas that could cost the signee money, freedom, or create surprise obligations.
- If the document is very one-sided against the signee, risk_score should be High.
- Base every claim strictly on text present in the document. Do not invent terms.
"""

    try:
        raw_response = await client.generate_response(prompt)

        # If Gemini (or its internal fallback) returned nothing, try direct Groq as last resort
        if not raw_response or len(raw_response.strip()) < 20:
            logger.warning("Primary generate_response returned empty. Trying direct Groq fallback...")
            try:
                raw_response = await client.groq_response(prompt)
            except Exception as groq_err:
                logger.error(f"Direct Groq fallback also failed: {groq_err}")
                raw_response = ""

        if not raw_response or len(raw_response.strip()) < 20:
            raise ValueError("Empty response from AI")

        # Clean common LLM markdown wrappers
        cleaned = raw_response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned.split("```json", 1)[1]
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```", 1)[1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()

        result = json.loads(cleaned)

        # Ensure all required keys exist (defensive)
        required = [
            "summary", "risk_score", "payment_terms", "late_fees",
            "termination", "renewal", "liability", "missing_signatures",
            "red_flags", "five_things_before_signing"
        ]
        for key in required:
            if key not in result:
                if key in ["summary", "risk_score"]:
                    result[key] = "Analysis incomplete" if key == "summary" else "Medium"
                else:
                    result[key] = []

        # Basic validation on five_things
        if not isinstance(result.get("five_things_before_signing"), list) or len(result["five_things_before_signing"]) == 0:
            result["five_things_before_signing"] = [
                "Review the full document carefully with a legal professional before signing.",
                "Check for any auto-renewal or long-term lock-in clauses.",
                "Verify all payment terms, fees, and penalties are clearly stated.",
                "Ensure termination and exit rights are fair and practical.",
                "Confirm there are no hidden liabilities or one-sided indemnities."
            ]

        return result

    except json.JSONDecodeError as je:
        logger.error(f"JSON parse error from AI response: {je}")
        # Fallback: return a safe structured response with raw text in summary
        return {
            "summary": "AI returned a response that could not be parsed as clean JSON. Raw output (first 800 chars): " + raw_response[:800] if 'raw_response' in locals() else "AI response could not be parsed.",
            "risk_score": "Medium",
            "payment_terms": [],
            "late_fees": [],
            "termination": [],
            "renewal": [],
            "liability": [],
            "missing_signatures": [],
            "red_flags": ["AI output formatting issue — please try analyzing again or use a shorter document."],
            "five_things_before_signing": [
                "The AI analysis encountered a formatting error. Try uploading again.",
                "If the issue persists, the document may be too long or complex — consider splitting or using a human review.",
                "Always double-check critical sections (payment, termination, liability) manually.",
                "Never rely solely on AI for high-stakes legal decisions.",
                "Contact support or try a different document if problems continue."
            ]
        }

    except Exception as e:
        logger.error(f"analyze_contract error: {e}")
        return {
            "summary": f"Analysis failed due to an unexpected error: {str(e)[:200]}",
            "risk_score": "High",
            "payment_terms": [],
            "late_fees": [],
            "termination": [],
            "renewal": [],
            "liability": [],
            "missing_signatures": [],
            "red_flags": [f"Technical error during analysis: {str(e)[:150]}"],
            "five_things_before_signing": [
                "A technical issue occurred while analyzing your contract.",
                "Please try uploading the PDF again in a few moments.",
                "If the problem continues, the document may be too large or the AI service may be temporarily unavailable.",
                "For important contracts, always have a qualified lawyer review them in addition to using this tool.",
                "You can also try exporting the extracted text and reviewing key sections manually."
            ]
        }