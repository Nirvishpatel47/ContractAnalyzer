// ============================================
// AI Contract Analyzer - Vanilla JavaScript
// Handles upload (click + drag-drop), analysis, results rendering,
// copy to clipboard, and export report
// ============================================

let currentAnalysis = null;

// DOM Elements
const uploadCard = document.getElementById('upload-card');
const fileInput = document.getElementById('file-input');
const analyzeBtn = document.getElementById('analyze-btn');
const fileInfo = document.getElementById('file-info');
const fileNameEl = document.getElementById('file-name');
const fileSizeEl = document.getElementById('file-size');
const removeBtn = document.getElementById('remove-btn');

const loadingEl = document.getElementById('loading');
const resultsEl = document.getElementById('results');
const errorEl = document.getElementById('error-box');
const errorMsgEl = document.getElementById('error-msg');

const dropzoneText = document.getElementById('dropzone-text');

// Selected file storage
let selectedFile = null;

// ========== FILE SELECTION ==========
function handleFileSelect(file) {
    if (!file) return;

    // Client-side validation
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showError('Please select a PDF file only.');
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showError('File is too large. Maximum size is 10 MB.');
        return;
    }
    if (file.size < 1024) {
        showError('File is too small to be a valid PDF.');
        return;
    }

    selectedFile = file;

    // Show file info
    fileNameEl.textContent = file.name;
    fileSizeEl.textContent = formatFileSize(file.size);
    fileInfo.classList.add('show');

    // Enable analyze button
    analyzeBtn.disabled = false;
    dropzoneText.textContent = 'File ready. Click Analyze or choose another PDF.';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function clearFile() {
    selectedFile = null;
    fileInput.value = '';
    fileInfo.classList.remove('show');
    analyzeBtn.disabled = true;
    dropzoneText.textContent = 'Drop your contract PDF here or click to browse';
    hideError();
    hideResults();
}

// ========== DRAG & DROP ==========
uploadCard.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadCard.classList.add('dragover');
});

uploadCard.addEventListener('dragleave', () => {
    uploadCard.classList.remove('dragover');
});

uploadCard.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadCard.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    handleFileSelect(file);
});

// Click to open file picker
uploadCard.addEventListener('click', (e) => {
    // Prevent triggering when clicking inside file-info or on button
    if (e.target.closest('#file-info') || e.target.closest('#analyze-btn')) return;
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    handleFileSelect(e.target.files[0]);
});

// Remove file button
removeBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    clearFile();
});

// ========== ANALYZE ==========
analyzeBtn.addEventListener('click', async () => {
    if (!selectedFile) return;

    hideError();
    hideResults();
    showLoading(true);
    analyzeBtn.disabled = true;

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `Server error: ${response.status}`);
        }

        const analysis = await response.json();
        currentAnalysis = analysis;

        showLoading(false);
        renderResults(analysis);
        showResults(true);

    } catch (err) {
        showLoading(false);
        showError(err.message || 'Failed to analyze the document. Please try again.');
        console.error(err);
    } finally {
        analyzeBtn.disabled = false;
    }
});

// ========== RENDER RESULTS ==========
function renderResults(analysis) {
    // Risk Score Badge
    const risk = (analysis.risk_score || 'Medium').toLowerCase();
    const riskBadge = document.getElementById('risk-badge');
    riskBadge.className = `risk-badge risk-${risk}`;
    riskBadge.innerHTML = `
        <span style="font-size:1.4rem;">${risk === 'low' ? '🟢' : risk === 'medium' ? '🟡' : '🔴'}</span>
        <span>Risk Score: <strong>${analysis.risk_score || 'Medium'}</strong></span>
    `;

    // Summary
    document.getElementById('summary-text').textContent = analysis.summary || 'No summary generated.';

    // Helper to render list sections
    function renderList(sectionId, items, emptyText = 'None detected in this document.') {
        const container = document.getElementById(sectionId);
        container.innerHTML = '';

        if (!items || items.length === 0) {
            const p = document.createElement('p');
            p.className = 'empty-state';
            p.textContent = emptyText;
            container.appendChild(p);
            return;
        }

        const ul = document.createElement('ul');
        items.forEach(item => {
            const li = document.createElement('li');
            li.textContent = item;
            ul.appendChild(li);
        });
        container.appendChild(ul);
    }

    renderList('payment-list', analysis.payment_terms);
    renderList('late-fees-list', analysis.late_fees);
    renderList('termination-list', analysis.termination);
    renderList('renewal-list', analysis.renewal);
    renderList('liability-list', analysis.liability);
    renderList('missing-list', analysis.missing_signatures);
    renderList('red-flags-list', analysis.red_flags, 'No red flags detected. Great!');

    // Critical 5 Things (always prominent)
    const fiveContainer = document.getElementById('five-things-list');
    fiveContainer.innerHTML = '';
    const fiveThings = analysis.five_things_before_signing || [];

    if (fiveThings.length > 0) {
        const ol = document.createElement('ol');
        fiveThings.forEach((item, index) => {
            const li = document.createElement('li');
            li.innerHTML = `<strong>${index + 1}.</strong> ${item}`;
            ol.appendChild(li);
        });
        fiveContainer.appendChild(ol);
    } else {
        const p = document.createElement('p');
        p.className = 'empty-state';
        p.textContent = 'No specific warnings generated. Review the document carefully.';
        fiveContainer.appendChild(p);
    }
}

function showResults(show) {
    resultsEl.style.display = show ? 'block' : 'none';
    if (!show) currentAnalysis = null;
}

function hideResults() {
    resultsEl.style.display = 'none';
}

// ========== COPY & EXPORT ==========
document.getElementById('copy-btn').addEventListener('click', async () => {
    if (!currentAnalysis) return;

    try {
        const jsonStr = JSON.stringify(currentAnalysis, null, 2);
        await navigator.clipboard.writeText(jsonStr);

        const originalText = event.currentTarget ? event.currentTarget.textContent : '';
        const btn = document.getElementById('copy-btn');
        const orig = btn.innerHTML;
        btn.innerHTML = '✅ Copied!';
        setTimeout(() => {
            btn.innerHTML = orig;
        }, 2000);
    } catch (e) {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = JSON.stringify(currentAnalysis, null, 2);
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        alert('Report copied to clipboard (JSON format)');
    }
});

document.getElementById('export-btn').addEventListener('click', async () => {
    if (!currentAnalysis) return;

    const btn = document.getElementById('export-btn');
    const originalText = btn.innerHTML;
    btn.innerHTML = '⏳ Generating report...';
    btn.disabled = true;

    try {
        const response = await fetch('/export', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentAnalysis)
        });

        if (!response.ok) throw new Error('Failed to generate export file');

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'Contract_Analysis_Report.txt';
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

    } catch (err) {
        showError('Could not export the report. Please try copying the JSON instead.');
        console.error(err);
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
});

document.getElementById('new-analysis-btn').addEventListener('click', () => {
    clearFile();
    hideResults();
    hideError();
    // Scroll to top upload area
    uploadCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
});

// ========== ERROR HANDLING ==========
function showError(message) {
    errorMsgEl.textContent = message;
    errorEl.style.display = 'block';
    // Auto hide after 8 seconds
    setTimeout(hideError, 8000);
}

function hideError() {
    errorEl.style.display = 'none';
}

function showLoading(show) {
    loadingEl.style.display = show ? 'block' : 'none';
    uploadCard.style.display = show ? 'none' : 'block';
}

// Keyboard support: Enter on upload card focuses file input (when no file selected)
uploadCard.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !selectedFile) {
        fileInput.click();
    }
});

// Make upload card focusable for accessibility
uploadCard.setAttribute('tabindex', '0');

// Initial state
analyzeBtn.disabled = true;
console.log('%c[AI Contract Analyzer] Frontend initialized successfully', 'color:#64748b');