// =============================================================
// CoffeeVision AI — History Page JavaScript
// =============================================================

const HISTORY_KEY = "coffeeVisionHistory";

function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => (
        { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
}

const num = (v, d) => Number(v || 0).toFixed(d);
const opt = (v, d = 0, suf = "") => (v === undefined || v === null ? "—" : Number(v).toFixed(d) + suf);

function readHistory() {
    try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]"); }
    catch { return []; }
}

function writeHistory(h) {
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(h)); } catch {}
}

function loadHistory() {
    const history = readHistory();
    const list = document.getElementById("historyList");
    const empty = document.getElementById("emptyHistory");
    const stats = document.getElementById("historyStats");
    const toolbar = document.getElementById("historyToolbar");

    if (history.length === 0) {
        list.innerHTML = "";
        empty.style.display = "block";
        stats.style.display = "none";
        toolbar.style.setProperty("display", "none", "important");
        return;
    }

    empty.style.display = "none";
    stats.style.display = "flex";
    toolbar.style.setProperty("display", "flex", "important");

    // Aggregate stats
    const totalBeans = history.reduce((s, e) => s + (e.total_beans || 0), 0);
    const withPrev = history.filter((e) => e.defect_prevalence !== undefined);
    const avgPrev = withPrev.length ? withPrev.reduce((s, e) => s + Number(e.defect_prevalence), 0) / withPrev.length : null;
    const gradeA = history.filter((e) => e.grade === "A").length;

    stats.innerHTML = [
        ["bi-collection-fill", history.length, "Analyses"],
        ["bi-grid-3x3-gap-fill", totalBeans, "Beans inspected"],
        ["bi-percent", avgPrev === null ? "—" : num(avgPrev, 1) + "%", "Avg. defect prevalence"],
        ["bi-award-fill", `${gradeA}<small class="fs-6 text-muted fw-normal"> / ${history.length}</small>`, "Grade A lots"],
    ].map(([icon, val, label]) => `
        <div class="col-6 col-lg-3">
            <div class="dashboard-stat">
                <div class="st-icon"><i class="bi ${icon}"></i></div>
                <h2>${val}</h2><span>${label}</span>
            </div>
        </div>`).join("");

    list.innerHTML = history.map((e, idx) => {
        const defects = (e.defect_table || [])
            .filter((d) => !d.is_healthy)
            .map((d) => esc(d.class_name))
            .join(", ") || "None";

        return `
        <div class="glass history-card mb-3 reveal" style="--d:${Math.min(idx, 8) * 0.04}s">
            <div class="row align-items-center g-3">
                <div class="col-3 col-md-1">
                    ${e.annotated_image_url
                        ? `<img class="history-thumb" src="${esc(e.annotated_image_url)}" alt="" onerror="this.style.visibility='hidden'">`
                        : ""}
                </div>
                <div class="col-9 col-md-1 d-flex justify-content-md-center">
                    <div class="history-grade-circle grade-${esc(e.grade)}">${esc(e.grade)}</div>
                </div>
                <div class="col-md-7">
                    <h5 class="mb-1">${esc(e.image_name)}</h5>
                    <p class="text-muted small mb-2"><i class="bi bi-calendar3 me-1"></i>${esc(e.timestamp)}</p>
                    <div class="mini-pills">
                        <span><b>${e.total_beans}</b> beans</span>
                        <span class="text-success"><b>${e.good_beans}</b> healthy</span>
                        <span><b>${e.defective_beans}</b> defective</span>
                        <span>prevalence <b>${opt(e.defect_prevalence, 1, "%")}</b></span>
                        <span class="text-danger">Cat 1 <b>${opt(e.category1_equivalents)}</b></span>
                        <span class="text-warning">Cat 2 <b>${opt(e.category2_equivalents)}</b></span>
                    </div>
                    <p class="small text-muted mt-2 mb-0">Defects: ${defects}</p>
                </div>
                <div class="col-md-3 d-flex gap-2 justify-content-md-end">
                    <button class="btn-cv btn-sm-cv" onclick="viewDetail(${idx})"><i class="bi bi-eye"></i>View</button>
                    <button class="btn-ghost btn-sm-cv btn-danger-ghost" onclick="deleteEntry(${Number(e.id)})" aria-label="Delete"><i class="bi bi-trash3"></i></button>
                </div>
            </div>
        </div>`;
    }).join("");

    if (window.cvObserveReveal) window.cvObserveReveal(list);
}

function viewDetail(idx) {
    const e = readHistory()[idx];
    if (!e) return;

    const defectRows = (e.defect_table || []).map((r) => `
        <tr>
            <td>${esc(r.class_name)}</td>
            <td>${r.category ? "Category " + r.category : (r.is_healthy ? "—" : "?")}</td>
            <td class="num">${r.count}</td>
            <td class="num">${r.percentage}%</td>
            <td class="num">${r.ratio ?? "—"}</td>
            <td class="num">${r.equivalents ?? "—"}</td>
        </tr>`).join("");

    const beanRows = (e.bean_table || []).slice(0, 100).map((b) => `
        <tr>
            <td class="text-muted">${b.bean_id}</td>
            <td>${esc(b.class_name)}</td>
            <td>${b.category ? "Category " + b.category : "—"}</td>
            <td class="num">${num(b.detection_confidence, 1)}%</td>
            <td class="num">${num(b.classification_confidence, 1)}%</td>
        </tr>`).join("");

    const tile = (v, label, cls = "") =>
        `<div class="col-6 col-md-4 col-lg-2"><div class="dashboard-stat"><h3 class="${cls}">${v}</h3><span>${label}</span></div></div>`;

    document.getElementById("historyModalBody").innerHTML = `
        <div class="row g-4 align-items-center mb-4">
            <div class="col-md-auto text-center">
                <div class="grade-ring grade-${esc(e.grade)}" style="--p:${Number(e.good_pct) || 0}; width:150px; height:150px">
                    <div class="grade-ring-inner">
                        <div class="grade-badge-large grade-${esc(e.grade)}" style="font-size:3.6rem">${esc(e.grade)}</div>
                        <small>Grade</small>
                    </div>
                </div>
            </div>
            <div class="col-md">
                <h3 style="font-family:var(--font-display)">${esc(e.grade_description)}</h3>
                <div class="meta-chips">
                    <span><i class="bi bi-image"></i>${esc(e.image_name)}</span>
                    <span><i class="bi bi-calendar3"></i>${esc(e.timestamp)}</span>
                    <span><i class="bi bi-stopwatch"></i>${esc(e.processing_time)}s</span>
                </div>
            </div>
        </div>

        <div class="row g-3 mb-4">
            ${tile(e.total_beans, "Total")}
            ${tile(e.good_beans, "Healthy", "text-success")}
            ${tile(e.defective_beans, "Defective", "text-danger")}
            ${tile(opt(e.defect_prevalence, 1, "%"), "Defect prevalence", "text-accent")}
            ${tile(opt(e.category1_equivalents), "Category 1 equiv.", "text-danger")}
            ${tile(opt(e.category2_equivalents), "Category 2 equiv.", "text-warning")}
        </div>

        ${e.annotated_image_url ? `
        <div class="annotated-wrap mb-4" style="cursor:default">
            <img src="${esc(e.annotated_image_url)}" alt="Annotated beans" onerror="this.parentElement.style.display='none'">
        </div>` : ""}

        <h6 class="result-title"><i class="bi bi-bar-chart-fill"></i>Defect summary</h6>
        <div class="table-scroll mb-4 mt-2">
            <table class="cv-table">
                <thead><tr><th>Class</th><th>Category</th><th class="num">Count</th><th class="num">%</th><th class="num">Beans / defect</th><th class="num">Full defects</th></tr></thead>
                <tbody>${defectRows || "<tr><td colspan='6'>No data</td></tr>"}</tbody>
            </table>
        </div>

        <h6 class="result-title"><i class="bi bi-list-ol"></i>Per-bean analysis</h6>
        <div class="table-scroll mt-2">
            <table class="cv-table">
                <thead><tr><th>#</th><th>Class</th><th>Category</th><th class="num">Det.</th><th class="num">Cls.</th></tr></thead>
                <tbody>${beanRows || "<tr><td colspan='5'>No data</td></tr>"}</tbody>
            </table>
        </div>
        ${(e.bean_table || []).length > 100 ? `<p class="text-muted small mt-2">… and ${e.bean_table.length - 100} more beans.</p>` : ""}

        <p class="disclaimer mt-4 mb-0"><i class="bi bi-info-circle me-1"></i>Illustrative results only. Image-based, SCA-referenced indicator; not an official 350 g SCA assessment.</p>`;

    bootstrap.Modal.getOrCreateInstance(document.getElementById("historyModal")).show();
}

function deleteEntry(id) {
    if (!confirm("Delete this history entry?")) return;
    writeHistory(readHistory().filter((e) => e.id !== id));
    loadHistory();
}

function clearAllHistory() {
    if (!confirm("Clear all analysis history? This cannot be undone.")) return;
    try { localStorage.removeItem(HISTORY_KEY); } catch {}
    loadHistory();
}

document.addEventListener("DOMContentLoaded", loadHistory);
