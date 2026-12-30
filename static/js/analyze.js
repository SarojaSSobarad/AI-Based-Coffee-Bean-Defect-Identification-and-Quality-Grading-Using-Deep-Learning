// =============================================================
// CoffeeVision AI — Analyze Page JavaScript
// =============================================================

let currentResult = null;

const HISTORY_KEY = "coffeeVisionHistory";

// 7 reported classes -> colour tier (Category 1 = red, Category 2 = amber)
const DEFECT_TIER = {
    "Healthy": "healthy",
    "Full Black": "severe", "Full Sour": "severe", "Severe Insect Damage": "severe",
    "Partial Black": "mild", "Partial Sour": "mild", "Slight Insect Damage": "mild",
};
const TIER_LABEL = { healthy: "Healthy", severe: "Category 1", mild: "Category 2" };
// Descriptions shown in "About the detected beans" and in the report
const CLASS_INFO = {
    "Healthy": {
        icon: "bi-check-circle-fill",
        summary: "A sound green bean with no visible physical defect.",
        looks: "Even green to bluish-green colour, intact shape, smooth surface, no holes or discoloration.",
        causes: "Ripe cherries picked at the right time, with good processing, drying and storage.",
        cup: "Contributes a clean cup with no defect-related taints.",
        action: "No action needed.",
    },
    "Full Black": {
        icon: "bi-circle-fill",
        summary: "The whole bean (more than half of it) is black or very dark brown, often shrunken.",
        looks: "Opaque black to dark-brown colour over most of the bean, frequently wrinkled or undersized.",
        causes: "Cherries left too long on the tree or ground, over-fermentation, fungal activity, or drought stress.",
        cup: "Dirty, mouldy, phenolic or ashy flavours. One of the most damaging defects.",
        action: "Remove by hand or colour sorting; review harvesting and drying.",
    },
    "Full Sour": {
        icon: "bi-droplet-fill",
        summary: "The whole bean (more than half of it) is yellowish to reddish brown from over-fermentation.",
        looks: "Light-brown, yellow-brown or reddish-brown colour, sometimes waxy; may smell sour or vinegary when cut.",
        causes: "Over-ripe cherries, over-fermentation, delays between picking and processing, dirty water or slow drying.",
        cup: "Sour, vinegary, fermented or onion-like flavours that can taint a whole batch.",
        action: "Remove by sorting; shorten fermentation and keep processing water clean.",
    },
    "Severe Insect Damage": {
        icon: "bi-bug-fill",
        summary: "The bean has three or more insect perforations.",
        looks: "Several small round holes or tunnels, usually from the coffee berry borer.",
        causes: "Coffee berry borer (Hypothenemus hampei) infestation in the field or in storage.",
        cup: "Dirty, sour or mouldy notes; the holes let moulds and moisture in.",
        action: "Remove by sorting; improve field pest control and storage hygiene.",
    },
    "Partial Black": {
        icon: "bi-circle-half",
        summary: "Less than half of the bean is black or dark brown.",
        looks: "Dark patches covering part of the bean, with the rest a normal green colour.",
        causes: "The same causes as Full Black, but less severe: over-ripeness, fermentation or fungal damage.",
        cup: "Can add earthy, musty or dirty notes, milder than Full Black.",
        action: "Sort out where possible; monitor harvest timing and drying.",
    },
    "Partial Sour": {
        icon: "bi-droplet-half",
        summary: "Less than half of the bean shows sour (yellow-brown to reddish) discoloration.",
        looks: "Partial yellowish, brownish or reddish areas on an otherwise normal bean.",
        causes: "Partial over-fermentation, over-ripe cherries or delays in processing and drying.",
        cup: "Mild sour or fermented notes, milder than Full Sour.",
        action: "Sort out where possible; control fermentation time.",
    },
    "Slight Insect Damage": {
        icon: "bi-bug",
        summary: "The bean has fewer than three small insect perforations.",
        looks: "One or two small holes, usually from the coffee berry borer.",
        causes: "Light coffee berry borer activity in the field or in storage.",
        cup: "Little direct effect, but the holes can let in mould if moisture is high.",
        action: "Acceptable in small numbers; watch for increasing infestation.",
    },
};

const tierOf = (name) => DEFECT_TIER[name] || "mild";

// ── DOM references ────────────────────────────────────────────
const imageInput     = document.getElementById("imageInput");
const analyzeBtn     = document.getElementById("analyzeBtn");
const previewArea    = document.getElementById("previewArea");
const previewImage   = document.getElementById("previewImage");
const previewInfo    = document.getElementById("previewInfo");
const errorMsg       = document.getElementById("errorMsg");
const progressArea   = document.getElementById("progressArea");
const resultsSection = document.getElementById("resultsSection");
const dropZone       = document.getElementById("dropZone");
const ANALYZE_LABEL  = '<i class="bi bi-cpu-fill"></i>Analyze using AI';

// ── File selection ────────────────────────────────────────────
imageInput.addEventListener("change", function () {
    const file = this.files[0];
    hideError();
    if (!file) return;

    const allowed = ["image/jpeg", "image/jpg", "image/png"];
    if (!allowed.includes(file.type)) {
        showError("Unsupported file. Upload a JPG, JPEG or PNG photo containing coffee beans.");
        analyzeBtn.disabled = true;
        return;
    }
    if (file.size > 50 * 1024 * 1024) {
        showError("Image size must be under 50 MB.");
        analyzeBtn.disabled = true;
        return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        previewArea.style.display = "block";
        dropZone.style.display = "none";
        const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
        previewInfo.textContent = `${file.name} · ${sizeMB} MB`;
    };
    reader.readAsDataURL(file);
    analyzeBtn.disabled = false;
});

document.getElementById("changeImageBtn").addEventListener("click", () => {
    imageInput.value = "";
    previewArea.style.display = "none";
    dropZone.style.display = "block";
    analyzeBtn.disabled = true;
    imageInput.click();
});

// ── Drag-and-drop ─────────────────────────────────────────────
["dragenter", "dragover"].forEach((ev) =>
    dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.add("drag-over"); })
);
["dragleave", "dragend"].forEach((ev) =>
    dropZone.addEventListener(ev, () => dropZone.classList.remove("drag-over"))
);
dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("drag-over");
    if (e.dataTransfer.files.length > 0) {
        imageInput.files = e.dataTransfer.files;
        imageInput.dispatchEvent(new Event("change"));
    }
});

// ── Analyze ───────────────────────────────────────────────────
analyzeBtn.addEventListener("click", runAnalysis);

async function runAnalysis() {
    const file = imageInput.files[0];
    if (!file) { showError("Please upload a coffee bean image."); return; }

    hideError();
    resultsSection.style.display = "none";
    showProgress(true);
    previewArea.classList.add("scanning");
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>Analyzing…';

    const formData = new FormData();
    formData.append("image", file);

    try {
        setStep(1);
        const response = await fetch("/api/analyze", { method: "POST", body: formData });

        let data;
        try { data = await response.json(); }
        catch { throw new Error(`Server error (${response.status}). Please try again.`); }

        if (!response.ok || data.error) {
            throw new Error(data.error || "Analysis failed. Please try again.");
        }

        setStep(2);
        await delay(250);
        setStep(3);
        await delay(300);
        setStep(4);
        await delay(300);

        currentResult = data;
        displayResults(data);
        saveToHistory(true);
    } catch (err) {
        showProgress(false);
        showError(err.message || "Analysis failed. Please try again.");
    } finally {
        previewArea.classList.remove("scanning");
        analyzeBtn.disabled = false;
        analyzeBtn.innerHTML = ANALYZE_LABEL;
    }
}

// ── Progress steps ────────────────────────────────────────────
function setStep(n) {
    document.querySelectorAll(".pstep").forEach((s, i) => {
        s.classList.remove("active", "done");
        if (i + 1 < n) s.classList.add("done");
        if (i + 1 === n) s.classList.add("active");
    });
    document.getElementById("analysisProgressBar").style.width = `${(n / 4) * 100}%`;
}

function showProgress(show) {
    progressArea.style.display = show ? "flex" : "none";
    if (show) setStep(1);
}

// ── Results ───────────────────────────────────────────────────
function displayResults(data) {
    showProgress(false);

    const grade = data.grade;

    document.getElementById("annotatedImage").src = data.annotated_image_url;

    // Grade hero (ring fills with the healthy-bean share)
    document.getElementById("gradeBanner").className = `glass result-hero mt-5 reveal in grade-banner-${grade}`;
    const badge = document.getElementById("gradeBadge");
    badge.textContent = grade;
    badge.className = `grade-badge-large grade-${grade}`;
    const ring = document.getElementById("gradeRing");
    ring.className = `grade-ring grade-${grade}`;
    ring.style.setProperty("--p", 0);
    requestAnimationFrame(() =>
        requestAnimationFrame(() => ring.style.setProperty("--p", Number(data.good_pct)))
    );
    document.getElementById("gradeDescription").textContent = data.grade_description;

    countUp("sumPrevalence", data.defect_prevalence, 1, "", "%");
    countUp("sumCat1", data.category1_equivalents, 0);
    countUp("sumCat2", data.category2_equivalents, 0);
    countUp("sumEquivalents", data.total_equivalents, 0);
    document.getElementById("sumEquivalentRate").textContent =
        `${Number(data.equivalent_rate_per_100_beans).toFixed(2)} per 100`;
    countUp("sumTotalBeans", data.total_beans, 0);
    countUp("sumGoodBeans", data.good_beans, 0, "", `<small class="fs-6 text-muted fw-normal"> · ${data.good_pct}%</small>`);
    countUp("sumDefectBeans", data.defective_beans, 0, "", `<small class="fs-6 text-muted fw-normal"> · ${data.defective_pct}%</small>`);

    // Category cards
    countUp("cat1Big", data.category1_equivalents, 0);
    countUp("cat2Big", data.category2_equivalents, 0);
    document.getElementById("cat1Rate").textContent = "Counted from this image";
    document.getElementById("cat2Rate").textContent = "Counted from this image";

    document.getElementById("metaChips").innerHTML = `
        <span><i class="bi bi-image"></i>${esc(data.image_name)}</span>
        <span><i class="bi bi-stopwatch"></i>${esc(data.processing_time)}s</span>
        <span><i class="bi bi-bounding-box-circles"></i>${esc(data.detection_method)}</span>
        <span><i class="bi bi-calendar3"></i>${esc(data.timestamp)}</span>
        <span><i class="bi bi-award"></i>${data.grading_mode === "single_bean"
            ? "Graded by bean category (single bean)"
            : "Graded by equivalents per 100 beans"}</span>`;

    renderDefectBars(data);
    renderAbout(data);
    renderEquivTable(data);
    renderBeanTable(data);
    generateReport(data);

    resultsSection.style.display = "block";
    if (window.cvObserveReveal) window.cvObserveReveal(resultsSection);
    setTimeout(() => resultsSection.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
}

function renderDefectBars(data) {
    const el = document.getElementById("simpleDefectResults");

    // All 7 classes, in fixed order (zero counts shown dimmed)
    el.innerHTML = (data.defect_table || []).map((row) => {
        const tier = tierOf(row.class_name);
        return `
        <div class="defect-bar-row tier-${tier}${row.count === 0 ? " zero" : ""}">
            <div class="defect-bar-head">
                <span class="name"><i></i><span style="color: var(--text)">${esc(row.class_name)}</span></span>
                <span class="val"><b>${row.count}</b> · ${row.percentage}%</span>
            </div>
            <div class="defect-track"><div class="defect-fill" data-w="${row.percentage}"></div></div>
        </div>`;
    }).join("");

    // Category mix: Healthy / Category 1 / Category 2 beans
    const total = data.total_beans || 1;
    const mix = { healthy: 0, severe: 0, mild: 0 };
    (data.defect_table || []).forEach((r) => { mix[tierOf(r.class_name)] += r.count; });

    document.getElementById("severityMix").innerHTML = `
        <div class="mix-bar">
            ${["healthy", "severe", "mild"].map((t) =>
                `<i class="tier-${t} defect-fill" data-w="${(mix[t] / total) * 100}"></i>`).join("")}
        </div>
        <div class="mix-legend">
            ${["healthy", "severe", "mild"].map((t) => `
                <div class="tier-${t}">
                    <strong>${mix[t]}</strong>
                    <small><i></i>${TIER_LABEL[t]}</small>
                </div>`).join("")}
        </div>`;

    requestAnimationFrame(() => requestAnimationFrame(() =>
        document.querySelectorAll("#simpleDefectResults .defect-fill, #severityMix .defect-fill")
            .forEach((f) => { f.style.width = `${f.dataset.w}%`; })
    ));
}

function renderAbout(data) {
    const present = (data.defect_table || []).filter((r) => r.count > 0);

    document.getElementById("aboutBeans").innerHTML = present.map((r) => {
        const info = CLASS_INFO[r.class_name] || { icon: "bi-question-circle", summary: "No description available." };
        const tier = tierOf(r.class_name);
        const col = present.length === 1 ? "col-12" : "col-md-6 col-xl-4";
        const equiv = r.is_healthy
            ? "No defect equivalent"
            : `${r.ratio} bean${r.ratio > 1 ? "s" : ""} = 1 full defect`;
        const fact = (icon, label, text) =>
            text ? `<div><i class="bi ${icon}"></i><span><b>${label}:</b> ${esc(text)}</span></div>` : "";

        return `
        <div class="${col}">
            <div class="about-card tier-${tier}">
                <div class="about-head">
                    <span class="about-icon"><i class="bi ${info.icon}"></i></span>
                    <h5>${esc(r.class_name)}</h5>
                    <span class="count">${r.count}<small>${r.count === 1 ? "bean" : "beans"} · ${r.percentage}%</small></span>
                </div>
                <p class="about-summary">${esc(info.summary)}</p>
                <div class="about-facts">
                    ${fact("bi-eye", "Looks like", info.looks)}
                    ${fact("bi-question-diamond", "Likely causes", info.causes)}
                    ${fact("bi-cup-hot", "Effect on cup", info.cup)}
                    ${fact("bi-tools", "What to do", info.action)}
                </div>
                <div class="about-foot">
                    <span class="tier-tag tier-${tier}">${TIER_LABEL[tier]}</span>
                    <span class="tier-tag" style="background: var(--surface-2); color: var(--muted)">${equiv}</span>
                </div>
            </div>
        </div>`;
    }).join("");
}

function renderEquivTable(data) {
    const rows = (data.defect_table || []).filter((r) => !r.is_healthy);
    const body = rows.map((r) => `
        <tr>
            <td>${esc(r.class_name)}</td>
            <td><span class="tier-tag tier-${tierOf(r.class_name)}">Category ${r.category}</span></td>
            <td class="num">${r.count}</td>
            <td class="num">${r.ratio}</td>
            <td class="num text-muted">⌊${r.count} ÷ ${r.ratio}⌋</td>
            <td class="num"><b>${r.equivalents}</b></td>
        </tr>`).join("");

    document.getElementById("equivTableBody").innerHTML = body + `
        <tr><td colspan="5"><b class="text-danger">Category 1 total</b></td><td class="num"><b class="text-danger">${data.category1_equivalents}</b></td></tr>
        <tr><td colspan="5"><b class="text-warning">Category 2 total</b></td><td class="num"><b class="text-warning">${data.category2_equivalents}</b></td></tr>`;
}

function renderBeanTable(data) {
    document.getElementById("beanTableBody").innerHTML = (data.bean_table || []).map((b) => {
        const tier = tierOf(b.class_name);
        const conf = Number(b.classification_confidence);
        return `
        <tr>
            <td class="text-muted">${b.bean_id}</td>
            <td>${esc(b.class_name)}</td>
            <td><span class="tier-tag tier-${tier}">${TIER_LABEL[tier]}</span></td>
            <td><span class="conf-bar"><i style="width:${conf}%"></i></span>${conf.toFixed(1)}%</td>
            <td class="num">${Number(b.detection_confidence).toFixed(1)}%</td>
        </tr>`;
    }).join("");
}

// ── Report ────────────────────────────────────────────────────
function generateReport(data) {
    const HR = "─".repeat(65);
    const DR = "═".repeat(65);

    const lines = [
        DR,
        "            COFFEEVISION AI — COFFEE BEAN QUALITY ASSESSMENT",
        "         Image-based, SCA-referenced defect assessment (7 classes)",
        DR,
        "",
        `Image            : ${data.image_name}`,
        `Date/Time        : ${data.timestamp}`,
        `Processing Time  : ${data.processing_time}s`,
        `Detection Method : ${data.detection_method}`,
        "",
        HR, "                              SUMMARY", HR,
        `Total beans detected (N) : ${data.total_beans}`,
        `Healthy beans            : ${data.good_beans} (${data.good_pct}%)`,
        `Defective beans          : ${data.defective_beans}`,
        `Defect share in image    : ${data.defect_prevalence}%`,
        `  = defective beans / detected beans`,
        "",
        HR, "                       DEFECT CLASSIFICATION", HR,
        `${"Class".padEnd(26)} ${"Count".padStart(6)} ${"% of N".padStart(8)}`,
        HR,
    ];

    data.defect_table.forEach((r) => {
        lines.push(`${r.class_name.padEnd(26)} ${String(r.count).padStart(6)} ${`${r.percentage}%`.padStart(8)}`);
    });

    lines.push(
        "",
        HR, "              SCA-REFERENCED FULL-DEFECT EQUIVALENTS", HR,
        `${"Defect".padEnd(24)} ${"Cat".padStart(4)} ${"Count".padStart(6)} ${"Ratio".padStart(6)} ${"Full defects".padStart(13)}`,
        HR,
    );

    data.defect_table.filter((r) => !r.is_healthy).forEach((r) => {
        lines.push(`${r.class_name.padEnd(24)} ${String(r.category).padStart(4)} ${String(r.count).padStart(6)} ${String(r.ratio).padStart(6)} ${String(r.equivalents).padStart(13)}`);
    });

    lines.push(
        HR,
        `Category 1 equivalents   : ${data.category1_equivalents}`,
        `Category 2 equivalents   : ${data.category2_equivalents}`,
        "  Each defect type is converted separately; fractions are discarded.",
        "",
        HR, "                  ABOUT THE DETECTED BEANS", HR,
        ...data.defect_table.filter((r) => r.count > 0).flatMap((r) => {
            const info = CLASS_INFO[r.class_name];
            if (!info) return [];
            return [
                `${r.class_name} (${r.count})`,
                `  ${info.summary}`,
                `  Looks like   : ${info.looks}`,
                `  Causes       : ${info.causes}`,
                `  Effect on cup: ${info.cup}`,
                "",
            ];
        }),
        HR, "                     PROJECT-SPECIFIC GRADE", HR,
        `Total equivalents (image): ${data.total_equivalents}`,
        `Equivalent rate per 100 beans: ${Number(data.equivalent_rate_per_100_beans).toFixed(2)}`,
        `Grade                    : ${data.grade} — ${data.grade_description}`,
        data.grading_mode === "single_bean"
            ? "  Single-bean rule (project-specific): Healthy = A, Category 2 = B, Category 1 = C."
            : "  Image thresholds (project-specific): A ≤ 5, B > 5 and ≤ 10, C > 10 equivalents per 100 beans.",
        "",
        HR, "                          PER-BEAN ANALYSIS", HR,
        `${"ID".padEnd(5)} ${"Class".padEnd(26)} ${"Cat".padStart(4)} ${"Det%".padStart(6)} ${"Cls%".padStart(6)}`,
        "─".repeat(52),
    );

    data.bean_table.forEach((b) => {
        lines.push([
            String(b.bean_id).padEnd(5),
            b.class_name.padEnd(26),
            (b.category ? String(b.category) : "—").padStart(4),
            `${Number(b.detection_confidence).toFixed(1)}%`.padStart(6),
            `${Number(b.classification_confidence).toFixed(1)}%`.padStart(6),
        ].join(" "));
    });

    lines.push(
        "", DR,
        "Illustrative results only. This is NOT an official 350 g SCA",
        "assessment. N is the number of beans detected in the image, not a",
        "350 g weighed sample. Grades A/B/C are project-specific thresholds,",
        "not official SCA grades.",
        DR,
    );

    document.getElementById("reportContent").textContent = lines.join("\n");
}

function copyReport() {
    const text = document.getElementById("reportContent").textContent;
    navigator.clipboard.writeText(text)
        .then(() => showToast("📋 Report copied to clipboard"))
        .catch(() => showToast("Could not copy — please select and copy manually."));
}

function downloadReport() {
    if (!currentResult) return;
    const text = document.getElementById("reportContent").textContent;
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    const base = String(currentResult.image_name || "coffee").replace(/\.[^.]+$/, "");
    a.href = URL.createObjectURL(blob);
    a.download = `coffeevision_report_${base}.txt`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ── History ───────────────────────────────────────────────────
function saveToHistory(silent) {
    if (!currentResult) return;
    const r = currentResult;
    try {
        let history = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
        history.unshift({
            id: Date.now(),
            version: 2,
            timestamp: r.timestamp,
            image_name: r.image_name,
            annotated_image_url: r.annotated_image_url,
            total_beans: r.total_beans,
            good_beans: r.good_beans,
            defective_beans: r.defective_beans,
            good_pct: r.good_pct,
            defective_pct: r.defective_pct,
            defect_prevalence: r.defect_prevalence,
            category1_equivalents: r.category1_equivalents,
            category2_equivalents: r.category2_equivalents,
            total_equivalents: r.total_equivalents,
            grade: r.grade,
            grade_description: r.grade_description,
            defect_table: r.defect_table,
            bean_table: r.bean_table,
            processing_time: r.processing_time,
        });
        localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, 50)));
        showToast(silent ? "✅ Analysis complete — saved to history" : "✅ Saved to history");
    } catch (e) {
        showToast("✅ Analysis complete (history could not be saved)");
    }
}

// ── Reset ─────────────────────────────────────────────────────
function resetAnalysis() {
    resultsSection.style.display = "none";
    imageInput.value = "";
    previewArea.style.display = "none";
    dropZone.style.display = "block";
    previewImage.src = "";
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = ANALYZE_LABEL;
    hideError();
    currentResult = null;
    window.scrollTo({ top: 0, behavior: "smooth" });
}

// ── Lightbox ──────────────────────────────────────────────────
const lightbox = document.getElementById("lightbox");
document.getElementById("annotatedWrap").addEventListener("click", () => {
    document.getElementById("lightboxImg").src = document.getElementById("annotatedImage").src;
    lightbox.classList.add("open");
});
lightbox.addEventListener("click", () => lightbox.classList.remove("open"));
document.addEventListener("keydown", (e) => { if (e.key === "Escape") lightbox.classList.remove("open"); });

// ── Helpers ───────────────────────────────────────────────────
function countUp(id, target, decimals = 0, prefix = "", suffixHtml = "") {
    const el = document.getElementById(id);
    if (!el) return;
    const end = Number(target) || 0;
    const dur = 1100;
    const t0 = performance.now();
    const step = (now) => {
        const p = Math.min(1, (now - t0) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        el.innerHTML = `${prefix}${(end * eased).toFixed(decimals)}${suffixHtml}`;
        if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
}

function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => (
        { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
}

function showError(msg) {
    errorMsg.innerHTML = `<i class="bi bi-exclamation-octagon-fill me-2"></i>${esc(msg)}`;
    errorMsg.style.display = "block";
}

function hideError() {
    errorMsg.style.display = "none";
    errorMsg.textContent = "";
}

function showToast(msg) {
    const toast = document.createElement("div");
    toast.className = "toast-notification";
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.classList.add("show"), 10);
    setTimeout(() => {
        toast.classList.remove("show");
        setTimeout(() => toast.remove(), 400);
    }, 3000);
}

function delay(ms) {
    return new Promise((res) => setTimeout(res, ms));
}
