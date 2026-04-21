const bootstrap = JSON.parse(document.getElementById("bootstrap-data").textContent);

const form = document.getElementById("analysis-form");
const presetStrip = document.getElementById("preset-strip");
const resetButton = document.getElementById("reset-form");
const formMessage = document.getElementById("form-message");
const analyzeButton = document.getElementById("analyze-button");

const riskScoreRing = document.getElementById("risk-score-ring");
const riskScoreValue = document.getElementById("risk-score-value");
const alertTitle = document.getElementById("alert-title");
const summaryText = document.getElementById("summary-text");
const riskLevelPill = document.getElementById("risk-level-pill");
const confidencePill = document.getElementById("confidence-pill");
const probabilityPill = document.getElementById("probability-pill");
const reasonsList = document.getElementById("reasons-list");
const recommendationsList = document.getElementById("recommendations-list");
const impactList = document.getElementById("impact-list");
const snapshotGrid = document.getElementById("snapshot-grid");
const historyList = document.getElementById("history-list");

const loginTimeValue = document.getElementById("login_time_value");
const failedAttemptsValue = document.getElementById("failed_attempts_value");

const fieldFormatters = {
    login_time: (value) => `${String(value).padStart(2, "0")}:00`,
    failed_attempts: (value) => `${value} attempt(s)`,
    ip_risk: (value) => (Number(value) === 1 ? "Unknown / risky IP" : "Known IP"),
    location_change: (value) => (Number(value) === 1 ? "Changed / unusual location" : "No unusual change"),
};

function getFormValues() {
    return {
        login_time: Number(form.elements.login_time.value),
        failed_attempts: Number(form.elements.failed_attempts.value),
        ip_risk: Number(form.elements.ip_risk.value),
        location_change: Number(form.elements.location_change.value),
    };
}

function updateFieldIndicators() {
    const values = getFormValues();
    loginTimeValue.textContent = fieldFormatters.login_time(values.login_time);
    failedAttemptsValue.textContent = fieldFormatters.failed_attempts(values.failed_attempts);
    renderSnapshot(values);
}

function setFormValues(values) {
    form.elements.login_time.value = values.login_time;
    form.elements.failed_attempts.value = values.failed_attempts;
    form.elements.ip_risk.value = values.ip_risk;
    form.elements.location_change.value = values.location_change;
    updateFieldIndicators();
}

function renderPresets() {
    presetStrip.innerHTML = "";

    bootstrap.presets.forEach((preset, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "preset-card";
        if (index === 0) {
            button.classList.add("active");
        }
        button.innerHTML = `<strong>${preset.name}</strong><span>${preset.description}</span>`;
        button.addEventListener("click", () => {
            document.querySelectorAll(".preset-card").forEach((item) => item.classList.remove("active"));
            button.classList.add("active");
            setFormValues(preset.values);
            submitAnalysis(preset.values);
        });
        presetStrip.appendChild(button);
    });
}

function renderSnapshot(values) {
    const entries = [
        ["Login Time", fieldFormatters.login_time(values.login_time)],
        ["Failed Attempts", fieldFormatters.failed_attempts(values.failed_attempts)],
        ["IP Reputation", fieldFormatters.ip_risk(values.ip_risk)],
        ["Location Change", fieldFormatters.location_change(values.location_change)],
    ];

    snapshotGrid.innerHTML = entries
        .map(
            ([label, value]) => `
                <div class="snapshot-card">
                    <strong>${label}</strong>
                    <span>${value}</span>
                </div>
            `
        )
        .join("");
}

function badgeClass(level) {
    const normalized = String(level || "").toLowerCase();
    if (["low", "medium", "high", "critical"].includes(normalized)) {
        return normalized;
    }
    return "neutral";
}

function renderList(listElement, items) {
    listElement.innerHTML = items.map((item) => `<li>${item}</li>`).join("");
}

function renderImpacts(impacts) {
    if (!impacts.length) {
        impactList.innerHTML = '<p class="empty-state">No impact data available.</p>';
        return;
    }

    impactList.innerHTML = impacts
        .map((item) => {
            const fillClass = item.impact >= 0 ? "positive" : "negative";
            const signedImpact = item.impact >= 0 ? `+${item.impact.toFixed(3)}` : item.impact.toFixed(3);
            return `
                <article class="impact-card">
                    <div class="impact-header">
                        <strong>${item.label}</strong>
                        <span class="status-kicker">${item.direction}</span>
                    </div>
                    <div class="impact-meta">
                        <span>${item.display_value}</span>
                        <span>SHAP impact ${signedImpact}</span>
                    </div>
                    <div class="impact-bar">
                        <span class="impact-fill ${fillClass}" style="width: ${Math.max(item.impact_strength, 8)}%"></span>
                    </div>
                    <p>${item.analysis}</p>
                </article>
            `;
        })
        .join("");
}

function renderHistory(history) {
    if (!history.length) {
        historyList.innerHTML = '<p class="empty-state">No analyses yet. Submit an event to start the log.</p>';
        return;
    }

    historyList.innerHTML = history
        .map(
            (item) => `
                <article class="history-card">
                    <header>
                        <strong>${item.message}</strong>
                        <time>${item.time}</time>
                    </header>
                    <p>${item.summary}</p>
                    <div class="badge-row">
                        <span class="badge ${badgeClass(item.risk_level)}">${item.risk_level}</span>
                        <span class="badge neutral">Risk ${item.risk_score}</span>
                    </div>
                </article>
            `
        )
        .join("");
}

function renderResult(result) {
    alertTitle.textContent = `${result.message} login event`;
    summaryText.textContent = result.summary;
    riskScoreValue.textContent = result.risk_score;
    riskScoreRing.style.setProperty("--score-angle", `${Math.round((result.risk_score / 100) * 360)}deg`);
    riskScoreRing.className = `score-ring ${badgeClass(result.risk_level)}`;

    riskLevelPill.className = `badge ${badgeClass(result.risk_level)}`;
    riskLevelPill.textContent = `${result.risk_level} risk`;

    confidencePill.className = "badge neutral";
    confidencePill.textContent = `Confidence ${result.confidence}%`;

    probabilityPill.className = "badge neutral";
    probabilityPill.textContent = `Probability ${(result.probability * 100).toFixed(1)}%`;

    renderList(reasonsList, result.reasons);
    renderList(recommendationsList, result.recommendations);
    renderImpacts(result.explanation.feature_impacts);
    renderHistory(result.recent_analyses || []);
}

async function submitAnalysis(values) {
    analyzeButton.disabled = true;
    formMessage.textContent = "Analyzing event and generating explanation...";

    try {
        const response = await fetch("/predict", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(values),
        });

        const result = await response.json();
        if (!response.ok) {
            const detailText = result.details
                ? Object.values(result.details).join(" ")
                : result.error || "Unable to analyze the event.";
            throw new Error(detailText);
        }

        renderResult(result);
        formMessage.textContent = "Analysis complete. Adjust the event to compare explanations.";
    } catch (error) {
        formMessage.textContent = error.message;
    } finally {
        analyzeButton.disabled = false;
    }
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    submitAnalysis(getFormValues());
});

form.elements.login_time.addEventListener("input", updateFieldIndicators);
form.elements.failed_attempts.addEventListener("input", updateFieldIndicators);
form.elements.ip_risk.addEventListener("change", updateFieldIndicators);
form.elements.location_change.addEventListener("change", updateFieldIndicators);

resetButton.addEventListener("click", () => {
    document.querySelectorAll(".preset-card").forEach((item, index) => {
        item.classList.toggle("active", index === 0);
    });
    setFormValues(bootstrap.default_sample);
    submitAnalysis(bootstrap.default_sample);
});

renderPresets();
setFormValues(bootstrap.default_sample);
renderHistory(bootstrap.recent_analyses || []);
submitAnalysis(bootstrap.default_sample);
