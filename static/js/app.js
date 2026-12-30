(() => {
  const form = document.getElementById("analysisForm");
  const input = document.getElementById("imageInput");
  const dropZone = document.getElementById("dropZone");
  const preview = document.getElementById("preview");
  const previewImage = document.getElementById("previewImage");
  const fileName = document.getElementById("fileName");
  const fileSize = document.getElementById("fileSize");
  const removeButton = document.getElementById("removeImage");
  const analyzeButton = document.getElementById("analyzeButton");
  const message = document.getElementById("message");
  const resultCard = document.getElementById("resultCard");
  const annotatedImage = document.getElementById("annotatedImage");
  const annotatedCard = document.getElementById("annotatedCard");
  const historyNote = document.getElementById("historyNote");
  const classRows = document.getElementById("classRows");
  const beanRows = document.getElementById("beanRows");
  const classDistribution = document.getElementById("classDistribution");
  const beanSort = document.getElementById("beanSort");
  const historyList = document.getElementById("historyList");
  const historyStatus = document.getElementById("historyStatus");
  const clearHistoryButton = document.getElementById("clearHistory");
  const HISTORY_KEY = "coffeeBeanAI.analysisHistory.v1";
  const HISTORY_LIMIT = 10;
  let latestReport = null;
  let previewUrl = null;

  function showMessage(text) {
    message.textContent = text;
    message.hidden = false;
  }

  function clearMessage() {
    message.textContent = "";
    message.hidden = true;
  }

  function selectFile(file) {
    clearMessage();
    resultCard.hidden = true;
    latestReport = null;
    if (!file) return;

    const validType = ["image/jpeg", "image/png"].includes(file.type);
    if (!validType) {
      input.value = "";
      analyzeButton.disabled = true;
      preview.hidden = true;
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = null;
      showMessage("Choose a JPG or PNG image.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      input.value = "";
      analyzeButton.disabled = true;
      preview.hidden = true;
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = null;
      showMessage("The image must be 10 MB or smaller.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    previewImage.src = previewUrl;
    fileName.textContent = file.name;
    fileSize.textContent = `${(file.size / 1024).toFixed(0)} KB`;
    preview.hidden = false;
    analyzeButton.disabled = false;
  }

  input.addEventListener("change", () => selectFile(input.files[0]));
  removeButton.addEventListener("click", () => {
    input.value = "";
    preview.hidden = true;
    resultCard.hidden = true;
    analyzeButton.disabled = true;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    clearMessage();
  });
  document.getElementById("analyzeAnother").addEventListener("click", () => {
    input.value = "";
    preview.hidden = true;
    resultCard.hidden = true;
    analyzeButton.disabled = true;
    latestReport = null;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    clearMessage();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  ["dragenter", "dragover"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropZone.classList.add("is-dragging");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropZone.classList.remove("is-dragging");
    });
  });
  dropZone.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    if (!file) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    selectFile(file);
  });

  function setText(id, value) {
    document.getElementById(id).textContent = value;
  }

  function percentage(value, total) {
    return total > 0 ? `${((value / total) * 100).toFixed(2)}%` : "0.00%";
  }

  function renderReport(report) {
    const summary = report.summary;
    const total = Number(summary.total_beans) || 0;
    const healthy = Number(summary.healthy_beans) || 0;
    const defective = Number(summary.defective_beans) || 0;
    const beans = report.beans;
    const averageConfidence = beans.length
      ? beans.reduce((sum, bean) => sum + Number(bean.confidence), 0) / beans.length
      : 0;
    const generatedAt = new Date(report.generatedAt);

    annotatedCard.hidden = !report.annotatedImage;
    historyNote.hidden = Boolean(report.annotatedImage);
    if (report.annotatedImage) annotatedImage.src = report.annotatedImage;
    setText("reportFileName", report.imageName);
    const reportTime = document.getElementById("reportTime");
    reportTime.dateTime = generatedAt.toISOString();
    reportTime.textContent = generatedAt.toLocaleString();
    setText("totalBeans", String(total));
    setText("healthyBeans", String(healthy));
    setText("healthyRate", percentage(healthy, total));
    setText("defectiveBeans", String(defective));
    setText("defectiveRate", percentage(defective, total));
    setText(
      "defectPrevalence",
      `${Number(summary.defect_prevalence_percent).toFixed(2)}%`
    );
    setText("categoryOne", String(summary.category_1_equivalents));
    setText(
      "categoryOneRate",
      `${Number(summary.category_1_per_100_beans).toFixed(2)} per 100 beans`
    );
    setText("categoryTwo", String(summary.category_2_equivalents));
    setText(
      "categoryTwoRate",
      `${Number(summary.category_2_per_100_beans).toFixed(2)} per 100 beans`
    );
    setText("totalEquivalents", String(summary.total_equivalents));
    setText(
      "equivalentRate",
      `${Number(summary.equivalent_rate_per_100_beans).toFixed(2)} per 100 beans`
    );
    setText("averageConfidence", `${averageConfidence.toFixed(2)}%`);
    setText("reportDisclaimer", summary.disclaimer);
    const gradeStatus = document.querySelector(".grade-status");
    const grade = summary.grade;
    gradeStatus.dataset.grade = grade || "none";
    setText("gradeStatusMark", grade || "—");
    setText(
      "gradeStatusTitle",
      grade ? `Grade ${grade} · ${summary.quality}` : "Grade not recorded"
    );
    setText(
      "gradeStatusNote",
      summary.grading_note ||
        "This saved report predates grading and does not include a grade."
    );

    classDistribution.replaceChildren();
    Object.entries(summary.class_counts).forEach(([className, count]) => {
      const share = total ? (Number(count) / total) * 100 : 0;
      const item = document.createElement("li");
      item.className = `distribution-item${className === "Healthy" ? " is-healthy" : " is-defect"}`;

      const heading = document.createElement("div");
      heading.className = "distribution-head";
      const name = document.createElement("span");
      const value = document.createElement("strong");
      name.textContent = className;
      value.textContent = `${count} · ${share.toFixed(1)}%`;
      heading.append(name, value);

      const track = document.createElement("div");
      track.className = "distribution-track";
      track.setAttribute("role", "progressbar");
      track.setAttribute("aria-label", `${className}: ${share.toFixed(1)}% of detected beans`);
      track.setAttribute("aria-valuemin", "0");
      track.setAttribute("aria-valuemax", "100");
      track.setAttribute("aria-valuenow", share.toFixed(1));
      const fill = document.createElement("div");
      fill.className = "distribution-fill";
      fill.style.width = `${share}%`;
      track.append(fill);
      item.append(heading, track);
      classDistribution.append(item);
    });

    classRows.replaceChildren();
    const defects = Object.entries(summary.class_counts).filter(
      ([className, count]) => className !== "Healthy" && count > 0
    );
    if (defects.length === 0) {
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 3;
      cell.textContent = "No defective beans were classified in this image.";
      row.append(cell);
      classRows.append(row);
    } else {
      defects.forEach(([className, count]) => {
        const row = document.createElement("tr");
        const name = document.createElement("td");
        const beans = document.createElement("td");
        const share = document.createElement("td");
        name.textContent = className;
        beans.textContent = String(count);
        share.textContent = percentage(count, total);
        row.append(name, beans, share);
        classRows.append(row);
      });
    }

    renderBeanRows(beans);
  }

  function renderBeanRows(beans) {
    beanRows.replaceChildren();
    const sortedBeans = [...beans];
    if (beanSort.value === "model-low") {
      sortedBeans.sort((left, right) => left.confidence - right.confidence);
    } else if (beanSort.value === "detection-low") {
      sortedBeans.sort(
        (left, right) =>
          left.detection_confidence - right.detection_confidence
      );
    }

    sortedBeans.forEach((bean) => {
      const row = document.createElement("tr");
      const number = document.createElement("td");
      const predictedClass = document.createElement("td");
      const confidence = document.createElement("td");
      const detectionConfidence = document.createElement("td");
      number.textContent = `#${String(bean.index).padStart(2, "0")}`;
      predictedClass.textContent = bean.class_name;
      confidence.textContent = `${Number(bean.confidence).toFixed(2)}%`;
      detectionConfidence.textContent = `${Number(bean.detection_confidence).toFixed(2)}%`;
      row.append(number, predictedClass, confidence, detectionConfidence);
      beanRows.append(row);
    });
  }

  function isValidHistoryReport(report) {
    return (
      report &&
      typeof report.id === "string" &&
      typeof report.imageName === "string" &&
      Number.isFinite(Date.parse(report.generatedAt)) &&
      report.summary &&
      Number.isFinite(Number(report.summary.total_beans)) &&
      Array.isArray(report.beans)
    );
  }

  function readHistory() {
    const saved = window.localStorage.getItem(HISTORY_KEY);
    if (!saved) return [];

    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) {
      throw new Error("Saved report history has an invalid format.");
    }
    return parsed.filter(isValidHistoryReport).slice(0, HISTORY_LIMIT);
  }

  function setHistoryStatus(text, isError = false) {
    historyStatus.textContent = text;
    historyStatus.classList.toggle("is-error", isError);
  }

  function renderHistory() {
    historyList.replaceChildren();
    try {
      const history = readHistory();
      clearHistoryButton.hidden = history.length === 0;
      if (!history.length) {
        const empty = document.createElement("li");
        empty.className = "history-empty";
        empty.textContent = "Your saved reports will appear here after analysis.";
        historyList.append(empty);
        setHistoryStatus("No reports saved yet.");
        return;
      }

      history.forEach((report) => {
        const item = document.createElement("li");
        item.className = "history-item";

        const details = document.createElement("div");
        details.className = "history-item-details";
        const title = document.createElement("strong");
        title.textContent = report.imageName;
        const metadata = document.createElement("span");
        metadata.textContent = new Date(report.generatedAt).toLocaleString();
        const stats = document.createElement("span");
        stats.textContent =
          `${report.summary.total_beans} detected · ` +
          `${Number(report.summary.defect_prevalence_percent).toFixed(2)}% prevalence`;
        details.append(title, metadata, stats);

        const actions = document.createElement("div");
        actions.className = "history-item-actions";
        const openButton = document.createElement("button");
        openButton.className = "text-button";
        openButton.type = "button";
        openButton.textContent = "View report";
        openButton.addEventListener("click", () => openHistoryReport(report));
        const deleteButton = document.createElement("button");
        deleteButton.className = "text-button is-danger";
        deleteButton.type = "button";
        deleteButton.textContent = "Remove";
        deleteButton.setAttribute("aria-label", `Remove ${report.imageName}`);
        deleteButton.addEventListener("click", () => deleteHistoryReport(report.id));
        actions.append(openButton, deleteButton);

        item.append(details, actions);
        historyList.append(item);
      });

      setHistoryStatus(
        `${history.length} of ${HISTORY_LIMIT} reports saved in this browser.`
      );
      clearHistoryButton.hidden = false;
    } catch (error) {
      clearHistoryButton.hidden = false;
      setHistoryStatus(
        `Browser history is unavailable: ${error.message}`,
        true
      );
    }
  }

  function storeHistoryReport(report) {
    const history = readHistory();
    const savedReport = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      imageName: report.imageName,
      generatedAt: report.generatedAt,
      summary: report.summary,
      beans: report.beans,
    };
    const updatedHistory = [savedReport, ...history].slice(0, HISTORY_LIMIT);
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify(updatedHistory));
    renderHistory();
  }

  function openHistoryReport(report) {
    latestReport = { ...report, annotatedImage: null };
    renderReport(latestReport);
    resultCard.hidden = false;
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function deleteHistoryReport(reportId) {
    try {
      const history = readHistory().filter((report) => report.id !== reportId);
      window.localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
      renderHistory();
    } catch (error) {
      setHistoryStatus(`Could not remove this report: ${error.message}`, true);
    }
  }

  clearHistoryButton.addEventListener("click", () => {
    if (!window.confirm("Clear all saved analysis reports from this browser?")) {
      return;
    }
    try {
      window.localStorage.removeItem(HISTORY_KEY);
      renderHistory();
    } catch (error) {
      setHistoryStatus(`Could not clear browser history: ${error.message}`, true);
    }
  });

  renderHistory();

  function csvCell(value) {
    let text = String(value ?? "");
    if (/^[=+\-@\t\r]/.test(text)) text = `'${text}`;
    return `"${text.replaceAll('"', '""')}"`;
  }

  function downloadCsv() {
    if (!latestReport) return;

    const { summary, beans, imageName, generatedAt } = latestReport;
    const total = Number(summary.total_beans) || 0;
    const rows = [
      ["Coffee Bean AI - Image Analysis Report"],
      ["Source image", imageName],
      ["Generated at", new Date(generatedAt).toISOString()],
      [],
      ["Summary", "Value"],
      ["Total beans detected", summary.total_beans],
      ["Healthy beans", summary.healthy_beans],
      ["Defective beans", summary.defective_beans],
      ["Defect prevalence (%)", summary.defect_prevalence_percent],
      [
        "Average model confidence (%)",
        beans.length
          ? (beans.reduce((sum, bean) => sum + Number(bean.confidence), 0) / beans.length).toFixed(2)
          : "0.00",
      ],
      ["Confidence note", "Top-class model confidence is not accuracy."],
      ["Category 1 equivalents", summary.category_1_equivalents],
      ["Category 1 equivalents per 100 beans", summary.category_1_per_100_beans],
      ["Category 2 equivalents", summary.category_2_equivalents],
      ["Category 2 equivalents per 100 beans", summary.category_2_per_100_beans],
      ["Total defect equivalents", summary.total_equivalents],
      ["Equivalent rate per 100 beans", summary.equivalent_rate_per_100_beans],
      [
        "Project grade",
        summary.grade ? `Grade ${summary.grade} - ${summary.quality}` : "Not recorded",
      ],
      ["Grading basis", summary.grading_note || "Not recorded"],
      ["Disclaimer", summary.disclaimer],
      [],
      ["SCA-referenced equivalence ratios", "Beans per equivalent", "Category"],
      ["Full Black", 1, "Category 1"],
      ["Full Sour", 1, "Category 1"],
      ["Severe Insect Damage", 5, "Category 1"],
      ["Partial Black", 3, "Category 2"],
      ["Partial Sour", 3, "Category 2"],
      ["Slight Insect Damage", 10, "Category 2"],
      [],
      ["Class distribution", "Beans", "Share (%)"],
      ...Object.entries(summary.class_counts).map(([name, count]) => [
        name,
        count,
        total ? ((Number(count) / total) * 100).toFixed(2) : "0.00",
      ]),
      [],
      ["Bean-by-bean predictions"],
      ["Bean", "Predicted class", "Model confidence (%)", "Detection confidence (%)"],
      ...beans.map((bean) => [
        bean.index,
        bean.class_name,
        bean.confidence,
        bean.detection_confidence,
      ]),
    ];
    const csv = `\uFEFF${rows.map((row) => row.map(csvCell).join(",")).join("\r\n")}`;
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const baseName = imageName
      .replace(/\.[^.]+$/, "")
      .replace(/[^a-z0-9_-]+/gi, "-")
      .replace(/^-+|-+$/g, "")
      .toLowerCase() || "coffee-bean";
    link.href = url;
    link.download = `${baseName}-analysis.csv`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function downloadJson() {
    if (!latestReport) return;

    const { annotatedImage, ...reportData } = latestReport;
    const blob = new Blob(
      [
        JSON.stringify(
          {
            report_version: 2,
            grading_status: reportData.summary.grade ? "assigned" : "not_recorded",
            grading_note:
              reportData.summary.grading_note ||
              "This saved report predates grading.",
            equivalence_ratios: [
              { defect: "Full Black", beans_per_equivalent: 1, category: 1 },
              { defect: "Full Sour", beans_per_equivalent: 1, category: 1 },
              {
                defect: "Severe Insect Damage",
                beans_per_equivalent: 5,
                category: 1,
              },
              { defect: "Partial Black", beans_per_equivalent: 3, category: 2 },
              { defect: "Partial Sour", beans_per_equivalent: 3, category: 2 },
              {
                defect: "Slight Insect Damage",
                beans_per_equivalent: 10,
                category: 2,
              },
            ],
            ...reportData,
          },
          null,
          2
        ),
      ],
      { type: "application/json;charset=utf-8" }
    );
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const baseName = latestReport.imageName
      .replace(/\.[^.]+$/, "")
      .replace(/[^a-z0-9_-]+/gi, "-")
      .replace(/^-+|-+$/g, "")
      .toLowerCase() || "coffee-bean";
    link.href = url;
    link.download = `${baseName}-analysis.json`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  document.getElementById("downloadCsv").addEventListener("click", downloadCsv);
  document.getElementById("downloadJson").addEventListener("click", downloadJson);
  beanSort.addEventListener("change", () => {
    if (latestReport) renderBeanRows(latestReport.beans);
  });
  document.getElementById("printReport").addEventListener("click", () => {
    const beanDetails = document.querySelector(".bean-details");
    const wasOpen = beanDetails.open;
    beanDetails.open = true;
    try {
      window.print();
    } finally {
      beanDetails.open = wasOpen;
    }
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const file = input.files[0];
    if (!file) {
      showMessage("Choose an image before starting the analysis.");
      return;
    }

    clearMessage();
    resultCard.hidden = true;
    analyzeButton.disabled = true;
    analyzeButton.classList.add("is-loading");
    analyzeButton.querySelector("span:first-child").textContent = "Analyzing";

    try {
      const body = new FormData();
      body.append("image", file);
      const response = await fetch("/api/analyze", { method: "POST", body });
      const responseText = await response.text();
      let result;
      try {
        result = JSON.parse(responseText);
      } catch {
        if (!response.ok) {
          throw new Error(
            `Analysis failed (HTTP ${response.status}). Check the server log.`
          );
        }
        throw new Error("The server returned an invalid response. Please try again.");
      }
      if (!response.ok) throw new Error(result.error || "Analysis failed.");

      latestReport = {
        summary: result.summary,
        beans: result.beans,
        imageName: file.name,
        generatedAt: new Date().toISOString(),
        annotatedImage: result.annotated_image,
      };
      renderReport(latestReport);
      resultCard.hidden = false;
      try {
        storeHistoryReport(latestReport);
      } catch (error) {
        setHistoryStatus(
          `Analysis succeeded, but this report could not be saved: ${error.message}`,
          true
        );
      }
      resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      showMessage(error.message || "Could not analyze this image. Please try again.");
    } finally {
      analyzeButton.disabled = false;
      analyzeButton.classList.remove("is-loading");
      analyzeButton.querySelector("span:first-child").textContent = "Analyze sample";
    }
  });
})();
