"""
app.py
FastAPI backend for the AI Contract Analyzer.
Uses your existing ParsePDF (pdf_parser) and GeminiFunctions (via ai_service).
Implements GET / , POST /analyze , POST /export exactly as requested.
Strong error handling for real-world PDF issues and AI failures.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Body
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import tempfile
import os
import asyncio
from typing import Dict, Any

from pdf_parser import ParsePDF
from ai_service import analyze_contract

app = FastAPI(
    title="AI Contract Analyzer",
    description="Upload any contract PDF and get instant structured risk analysis powered by Gemini + Groq fallback. Built by reusing your existing PDF parser and Gemini connection.",
    version="1.0.0"
)

# Mount static files and templates
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the single modern UI page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/analyze")
async def analyze_pdf(file: UploadFile = File(...)):
    """
    Main analysis endpoint.
    - Validates PDF
    - Saves to secure temp file
    - Calls your ParsePDF (full OCR + tables + figures)
    - Calls analyze_contract (your Gemini logic with expert prompt)
    - Returns clean JSON or clear error
    """
    # 1. Basic validation
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported. Please upload a valid contract PDF.")

    # Read content first to check size (UploadFile is async)
    contents = await file.read()
    file_size = len(contents)

    MAX_SIZE = 10 * 1024 * 1024  # 10 MB
    if file_size > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"PDF is too large ({file_size / (1024*1024):.1f} MB). Maximum allowed size is 10 MB for fast and reliable analysis."
        )

    if file_size < 1024:  # ~1KB minimum
        raise HTTPException(status_code=400, detail="The uploaded file is too small to be a valid PDF contract.")

    # 2. Save to temporary file (secure, auto-cleaned)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf", prefix="contract_") as tmp_file:
            tmp_file.write(contents)
            tmp_path = tmp_file.name

        # 3. Extract text using YOUR existing parser
        extracted_text = await ParsePDF(tmp_path)

        if extracted_text is False or not isinstance(extracted_text, str) or len(extracted_text.strip()) < 50:
            raise HTTPException(
                status_code=422,
                detail="Could not extract readable text from this PDF. It may be corrupted, image-only without OCR support, password-protected, or empty. Please try a different file or ensure the PDF contains selectable text."
            )

        # 4. Run AI analysis using YOUR existing Gemini connection + fallback
        analysis_result: Dict[str, Any] = await analyze_contract(extracted_text)

        # 5. Success response
        return JSONResponse(
            content=analysis_result,
            headers={"X-Analysis-Status": "success"}
        )

    except HTTPException:
        raise  # re-raise our controlled errors
    except Exception as e:
        # Catch-all for unexpected issues (network, parsing edge cases, etc.)
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error during analysis: {str(e)[:300]}. Please try again or contact support if the issue persists."
        )
    finally:
        # Always clean up temp file
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass  # best effort cleanup


@app.post("/export")
async def export_report(analysis: Dict[str, Any] = Body(...)):
    """
    Export endpoint.
    Accepts the analysis JSON from frontend and returns a nicely formatted .txt report
    ready for download / printing / sharing with lawyer.
    """
    if not analysis or not isinstance(analysis, dict):
        raise HTTPException(status_code=400, detail="Invalid analysis data for export.")

    # Build clean, professional report
    lines = []
    lines.append("=" * 70)
    lines.append("AI CONTRACT ANALYZER - DETAILED REPORT")
    lines.append("=" * 70)
    lines.append("")
    lines.append(f"Risk Score: {analysis.get('risk_score', 'N/A').upper()}")
    lines.append("")
    lines.append("SUMMARY")
    lines.append("-" * 70)
    lines.append(analysis.get("summary", "No summary available."))
    lines.append("")

    # Helper to render list sections
    def add_section(title: str, key: str):
        items = analysis.get(key, []) or []
        lines.append(title)
        lines.append("-" * 70)
        if items and len(items) > 0:
            for item in items:
                lines.append(f"• {item}")
        else:
            lines.append("None detected in this document.")
        lines.append("")

    add_section("PAYMENT TERMS", "payment_terms")
    add_section("LATE FEES & PENALTIES", "late_fees")
    add_section("TERMINATION CLAUSES", "termination")
    add_section("RENEWAL / AUTO-RENEWAL", "renewal")
    add_section("LIABILITY & INDEMNITY", "liability")
    add_section("MISSING SIGNATURES / DATES / BLANK FIELDS", "missing_signatures")
    add_section("RED FLAGS & SUSPICIOUS CLAUSES", "red_flags")

    # The most important section
    five_things = analysis.get("five_things_before_signing", []) or []
    lines.append("🚨 5 THINGS YOU SHOULD NOTICE BEFORE SIGNING")
    lines.append("-" * 70)
    if five_things:
        for i, item in enumerate(five_things, 1):
            lines.append(f"{i}. {item}")
    else:
        lines.append("No specific warnings generated. Please review the full document carefully.")
    lines.append("")

    lines.append("=" * 70)
    lines.append("DISCLAIMER: This AI analysis is for informational purposes only and does not constitute legal advice.")
    lines.append("Always consult a qualified attorney for important contracts. Generated by AI Contract Analyzer.")
    lines.append("=" * 70)

    report_text = "\n".join(lines)

    # Return as downloadable file
    def file_generator():
        yield report_text.encode("utf-8")

    filename = "Contract_Analysis_Report.txt"
    return StreamingResponse(
        file_generator(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Report-Type": "contract-analysis"
        }
    )


# Health check (useful for deployment)
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "AI Contract Analyzer", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )