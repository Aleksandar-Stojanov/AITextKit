let currentMode = "formality";
let originalText = "";
let lastDetection = null;

function showLoading(msg = "Processing...") {
    // Display loading overlay with custom message and disable all buttons
    document.getElementById("loadingText").textContent = msg;
    document.getElementById("loadingContainer").classList.remove("hidden");
    disableButtons(true);
}

function hideLoading() {
    // Hide loading overlay and re-enable buttons
    document.getElementById("loadingContainer").classList.add("hidden");
    disableButtons(false);
}

function showToast(msg) {
    // Display temporary toast notification for 4 seconds
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    setTimeout(() => el.classList.add("hidden"), 4000);
}

function disableButtons(disabled) {
    // Enable or disable all buttons on the page
    document.querySelectorAll("button").forEach(b => b.disabled = disabled);
}

function switchMode(mode) {
    // Switch between formality, AI detection, and PDF generation modes
    // Hides/shows relevant UI sections
    currentMode = mode;

    document.querySelectorAll(".mode-btn").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.mode === mode);
    });

    document.getElementById("formalityModule").style.display = mode === "formality" ? "block" : "none";
    document.getElementById("aiModule").style.display = mode === "ai" ? "block" : "none";
    document.getElementById("pdfModule").style.display = mode === "pdf" ? "block" : "none";

    resetUI();
}

function resetUI() {
    // Clear all badges, outputs, and reset form inputs
    document.getElementById("inputBadges").innerHTML = "";

    // Formality-specific resets
    document.getElementById("customPromptSection").style.display = "none";
    document.getElementById("transformButtons").style.display = "none";
    document.getElementById("outputSection").style.display = "none";
    document.getElementById("customPrompt").value = "";

    lastDetection = null;
}

function displayFormalityBadges(containerId, level, score) {
    // Render formality classification badges with score
    const cls = level.includes("Informal") ? "badge-informal" :
                level.includes("Formal") ? "badge-formal" : "badge-neutral";

    const html = `
        <span class="badge ${cls}">${level}</span>
        <span class="badge score-badge">Score: ${Number(score).toFixed(2)}</span>
    `;
    document.getElementById(containerId).innerHTML = html;
}

function displayAIBadges(containerId, isAi, aiScore, aiLabel) {
    // Render AI detection badges with probability breakdown
    const aiPct = (aiScore * 100).toFixed(0);
    const humanPct = (100 - aiScore * 100).toFixed(0);
    const badgeCls = isAi ? "badge-ai" : "badge-human";
    const mainLabel = isAi ? "AI-Generated" : "Human-Written";

    const html = `
        <span class="badge ${badgeCls}">
            ${mainLabel}<br>
            <small>${aiPct}% AI • ${humanPct}% Human</small>
        </span>
    `;
    document.getElementById(containerId).innerHTML = html;
}

function analyzeFormality() {
    // Send text to /api/detect-formality and display results
    // Shows transformation buttons based on current formality level
    const text = document.getElementById("inputText").value.trim();
    if (!text) {
        alert("Please enter text first!");
        return;
    }

    originalText = text;
    showLoading("Analyzing formality...");
    resetUI();

    fetch("/api/detect-formality", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
    })
    .then(resp => resp.json().then(data => ({ok: resp.ok, data})))
    .then(({ok, data}) => {
        if (!ok) throw new Error(data.detail || "Detection failed");

        lastDetection = data;
        displayFormalityBadges("inputBadges", data.formality_level, data.score);

        document.getElementById("customPromptSection").style.display = "block";
        document.getElementById("transformButtons").style.display = "flex";

        if (data.is_neutral) {
            document.getElementById("formalizeBtn").style.display = "inline-block";
            document.getElementById("informalizeBtn").style.display = "inline-block";
        } else if (data.is_informal) {
            document.getElementById("formalizeBtn").style.display = "inline-block";
            document.getElementById("informalizeBtn").style.display = "none";
        } else {
            document.getElementById("formalizeBtn").style.display = "none";
            document.getElementById("informalizeBtn").style.display = "inline-block";
        }

        showToast(`Detected: ${data.formality_level}`);
    })
    .catch(err => {
        alert("Analysis failed: " + err.message);
    })
    .finally(() => {
        hideLoading();
    });
}

function analyzeAI() {
    // Send text to /api/detect-ai and display classification results
    const text = document.getElementById("inputText").value.trim();
    if (!text) {
        alert("Please enter text first!");
        return;
    }

    showLoading("Detecting AI...");

    fetch("/api/detect-ai", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
    })
    .then(resp => resp.json().then(data => ({ok: resp.ok, data})))
    .then(({ok, data}) => {
        if (!ok) throw new Error(data.detail || "Detection failed");

        displayAIBadges("inputBadges", data.is_ai, data.ai_score, data.ai_label);
        showToast(`Result: ${data.ai_label}`);
    })
    .catch(err => {
        alert("AI detection failed: " + err.message);
    })
    .finally(() => {
        hideLoading();
    });
}

function transformText(direction) {
    // Transform text formality using /api/transform-formality
    // Direction can be 'formalize' or 'informalize'
    if (!originalText) {
        alert("Please analyze text first!");
        return;
    }

    const customPrompt = document.getElementById("customPrompt").value.trim();
    const actionName = direction === "formalize" ? "Formalizing" : "Making casual";

    showLoading(customPrompt ? `${actionName} with custom prompt...` : `${actionName}...`);

    document.getElementById("outputSection").style.display = "block";
    document.getElementById("outputText").textContent = "Transforming...";
    document.getElementById("outputText").classList.add("empty");

    fetch("/api/transform-formality", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            text: originalText,
            direction: direction,
            custom_prompt: customPrompt
        })
    })
    .then(resp => resp.json().then(data => ({ok: resp.ok, data})))
    .then(({ok, data}) => {
        if (!ok) throw new Error(data.detail || "Transformation failed");

        document.getElementById("outputText").textContent = data.transformed_text;
        document.getElementById("outputText").classList.remove("empty");

        displayFormalityBadges("outputBadges", data.formality_level, data.score);

        const statusMsg = data.success ?
            `✓ Success in ${data.attempts} attempt(s)` :
            `⚠ Partial result after ${data.attempts} attempts`;

        showToast(statusMsg);
    })
    .catch(err => {
        document.getElementById("outputText").textContent = "Transformation failed: " + err.message;
        document.getElementById("outputText").classList.remove("empty");
    })
    .finally(() => {
        hideLoading();
    });
}

function handlePdfUpload(event) {
    // Process uploaded PDF file and extract text
    // Automatically analyzes based on current mode
    const file = event.target.files[0];
    if (!file) return;

    showLoading("Extracting PDF...");
    resetUI();

    const formData = new FormData();
    formData.append("file", file);

    fetch(`/api/upload-pdf?mode=${currentMode}`, {
        method: "POST",
        body: formData
    })
    .then(resp => resp.json().then(data => ({ok: resp.ok, data})))
    .then(({ok, data}) => {
        if (!ok) throw new Error(data.detail || "PDF upload failed");

        document.getElementById("inputText").value = data.extracted_text;
        originalText = data.extracted_text;

        if (currentMode === "formality") {
            displayFormalityBadges("inputBadges", data.formality_level, data.score);
            lastDetection = {
                formality_level: data.formality_level,
                score: data.score,
                is_informal: data.is_informal,
                is_neutral: data.is_neutral
            };

            document.getElementById("customPromptSection").style.display = "block";
            document.getElementById("transformButtons").style.display = "flex";

            if (data.is_neutral) {
                document.getElementById("formalizeBtn").style.display = "inline-block";
                document.getElementById("informalizeBtn").style.display = "inline-block";
            } else if (data.is_informal) {
                document.getElementById("formalizeBtn").style.display = "inline-block";
                document.getElementById("informalizeBtn").style.display = "none";
            } else {
                document.getElementById("formalizeBtn").style.display = "none";
                document.getElementById("informalizeBtn").style.display = "inline-block";
            }
        } else if (currentMode === "ai") {
            displayAIBadges("inputBadges", data.is_ai, data.ai_score, data.ai_label);
        }

        showToast("PDF loaded successfully!");
    })
    .catch(err => {
        alert("PDF extraction failed: " + err.message);
    })
    .finally(() => {
        hideLoading();
        event.target.value = "";
    });
}

function generatePdf() {
    // Generate and download PDF from input text
    // Uses custom styling instructions if provided
    const text = document.getElementById("inputText").value.trim();
    const customInstructions = document.getElementById("pdfCustomInstructions").value.trim();

    if (!text) {
        alert("Please enter text first!");
        return;
    }

    showLoading("Generating PDF...");

    fetch("/api/generate-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            text,
            title: "Generated Document",
            custom_instructions: customInstructions
        })
    })
    .then(resp => {
        if (!resp.ok) throw new Error("PDF generation failed");
        return resp.blob();
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "generated_document.pdf";
        a.click();
        window.URL.revokeObjectURL(url);

        showToast("PDF downloaded!");
    })
    .catch(err => {
        alert("Export failed: " + err.message);
    })
    .finally(() => {
        hideLoading();
    });
}

window.addEventListener('load', function() {
    const inputText = document.getElementById("inputText");
    if (inputText) {
        inputText.addEventListener("input", function() {
            this.style.height = "auto";
            this.style.height = (this.scrollHeight) + "px";
        });
    }
});