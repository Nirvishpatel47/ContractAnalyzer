# 🚀 AI Contract Analyzer

A lightweight, production-ready FastAPI web app that helps freelancers, employees, students, founders, and small businesses instantly analyze contracts, rental agreements, employment offers, NDAs, terms & conditions, and any legal PDF before signing.

**Key Features:**
- Upload any PDF contract → AI extracts text + tables (using advanced OCR & layout)
- Powered by Gemini 2.5 Flash Lite (with automatic Groq fallback on rate limits)
- Detects 20+ risk categories: payment terms, hidden fees, auto-renewal, termination, liability, IP, confidentiality, red flags, missing signatures, etc.
- **Always highlights the 5 most critical things you should notice before signing**
- Clean modern UI (pure HTML/CSS/JS, no frameworks)
- One-click copy JSON or export full report as .txt
- Handles errors gracefully (corrupt PDF, large files, API issues)

## Quick Start (Ready to Run)

1. **Clone / Download** this folder
2. **Get API Keys** (free tiers available):
   - Gemini: https://aistudio.google.com/app/apikey
   - Groq (fallback): https://console.groq.com/keys
3. Copy `.env.example` → `.env` and paste your keys
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the server:
   ```bash
   uvicorn app:app --reload
   ```
6. Open http://127.0.0.1:8000 in your browser

Upload a sample contract PDF and click **Analyze Contract**.

## Project Structure (10 files max)

```
ai-contract-analyzer/
├── app.py                 # FastAPI backend (routes + error handling)
├── ai_service.py          # Contract analysis prompt + JSON parsing + AI call
├── pdf_parser.py          # Reuses your existing ParsePDF (docling + OCR + figure handling)
├── gemini_api.py          # Reuses your existing GeminiFunctions (Gemini + Groq fallback)
├── templates/
│   └── index.html         # Single-page modern UI
├── static/
│   ├── style.css          # Clean custom CSS (no Tailwind/Bootstrap)
│   └── script.js          # Vanilla JS: upload, drag-drop, fetch, render results
├── requirements.txt
├── .env.example
└── README.md
```

## How It Works (Reuses Your Code)

- `pdf_parser.py` → directly uses your `ParsePDF()` function (text + tables + OCR + optional figure analysis)
- `gemini_api.py` → directly uses your `GeminiFunctions.generate_response()` (primary Gemini, auto fallback to Groq)
- `ai_service.py` → crafts expert lawyer-style prompt → calls your AI class → robust JSON parsing
- `app.py` → orchestrates everything with proper error handling for invalid/corrupt/large/empty PDFs and API timeouts

## API Endpoints

- `GET /` → Beautiful upload UI
- `POST /analyze` → UploadFile → returns structured JSON analysis
- `POST /export` → Send analysis JSON → downloads clean .txt report

## Risk Detection Highlights

The AI is prompted to find:
- Payment terms, late fees, hidden charges
- Auto-renewal, termination, cancellation, refund rules
- Liability, indemnity, confidentiality, IP ownership
- Deadlines, responsibilities, penalty clauses
- Missing signatures/dates/blank fields
- Risky / unfair / suspicious language
- Employment / internship / privacy risks
- **🚨 Top 5 actionable warnings before signing** (the star feature)

## Error Handling

- Invalid file type / too large (>10MB) → clear message
- Corrupt / unreadable PDF → "Failed to extract text..."
- Empty document → handled
- Gemini rate limit / quota → auto switches to Groq
- Network / timeout → user-friendly error + retry option
- JSON parse fallback → still shows raw insights if needed

## Production Notes

- Beginner-friendly, modular, well-commented code
- No database, no React — pure FastAPI + vanilla frontend
- Ready for deployment (Docker, Railway, Render, etc.)
- Add your own logging / rate limiting / auth if scaling

## Example Use Cases

- Freelance contracts / service agreements
- Job offers / internship letters
- Rental / lease agreements
- Privacy policies / Terms of Service
- Vendor / partnership contracts
- Any legal document you need to sign

**Never sign blind again.** Analyze in seconds.

Built by extending your existing PDFParser + Gemini connection exactly as requested.

---

**Need help?** Check the code comments in `app.py` and `ai_service.py`. Everything is designed to be easy to read and modify.