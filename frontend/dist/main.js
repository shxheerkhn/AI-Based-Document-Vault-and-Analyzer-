import { ApiError, checkHealth, deleteDocument, downloadUrl, getApiBase, getDocument, listDocuments, setApiBase, updateDocument, uploadDocument, } from "./api.js";
const ledgerList = document.getElementById("ledger-list");
const detailPanel = document.getElementById("detail-panel");
const refreshBtn = document.getElementById("refresh-btn");
const newEntryBtn = document.getElementById("new-entry-btn");
const apiBaseInput = document.getElementById("api-base");
const statusDot = document.getElementById("status-dot");
const toast = document.getElementById("toast");
const entryCount = document.getElementById("entry-count");
let documents = [];
let selectedId = null;
let toastTimer;
// ---------- helpers ----------
function formatBytes(bytes) {
    if (bytes < 1024)
        return `${bytes} B`;
    const units = ["KB", "MB", "GB"];
    let value = bytes / 1024;
    let unitIndex = 0;
    while (value >= 1024 && unitIndex < units.length - 1) {
        value /= 1024;
        unitIndex += 1;
    }
    return `${value.toFixed(1)} ${units[unitIndex]}`;
}
function formatDate(iso) {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime()))
        return iso;
    return date.toLocaleString(undefined, {
        year: "numeric",
        month: "short",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
    });
}
function entryNumber(index) {
    return String(index + 1).padStart(3, "0");
}
function sealInitials(category) {
    const source = (category || "DV").trim();
    const parts = source.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
        return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return source.slice(0, 2).toUpperCase();
}
function showToast(message, tone = "notice") {
    toast.textContent = message;
    toast.dataset.tone = tone;
    toast.hidden = false;
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => {
        toast.hidden = true;
    }, 4200);
}
function describeError(err) {
    if (err instanceof ApiError)
        return err.message;
    if (err instanceof TypeError) {
        return "Could not reach the vault address. Confirm the API is running and the address is correct.";
    }
    if (err instanceof Error)
        return err.message;
    return "An unexpected error occurred.";
}
async function refreshStatus() {
    const healthy = await checkHealth();
    statusDot.dataset.state = healthy ? "online" : "offline";
    statusDot.title = healthy ? "Vault reachable" : "Vault unreachable";
}
// ---------- ledger rendering ----------
function renderLedger() {
    ledgerList.innerHTML = "";
    entryCount.textContent = String(documents.length);
    if (documents.length === 0) {
        const empty = document.createElement("li");
        empty.className = "ledger-empty";
        empty.textContent = "The vault is empty. Record the first entry above.";
        ledgerList.appendChild(empty);
        return;
    }
    documents.forEach((doc, index) => {
        const item = document.createElement("li");
        item.className = "ledger-item";
        item.dataset.id = doc.id;
        if (doc.id === selectedId)
            item.classList.add("is-selected");
        const seal = document.createElement("span");
        seal.className = "mini-seal";
        seal.textContent = sealInitials(doc.category);
        const info = document.createElement("div");
        info.className = "ledger-item-info";
        const title = document.createElement("p");
        title.className = "ledger-item-title";
        title.textContent = doc.title || doc.filename;
        const meta = document.createElement("p");
        meta.className = "ledger-item-meta";
        meta.innerHTML = `<span class="entry-no">No. ${entryNumber(index)}</span> ${doc.category || "Uncategorized"}`;
        info.appendChild(title);
        info.appendChild(meta);
        item.appendChild(seal);
        item.appendChild(info);
        item.addEventListener("click", () => selectDocument(doc.id));
        ledgerList.appendChild(item);
    });
}
// ---------- detail / forms ----------
function renderUploadForm() {
    selectedId = null;
    renderLedger();
    detailPanel.innerHTML = "";
    const heading = document.createElement("h2");
    heading.className = "panel-heading";
    heading.textContent = "New Entry";
    const sub = document.createElement("p");
    sub.className = "panel-subtext";
    sub.textContent =
        "Submit a PDF or TXT file. It will be validated, stored, and analyzed automatically.";
    const form = document.createElement("form");
    form.className = "entry-form";
    const fileLabel = document.createElement("label");
    fileLabel.className = "file-drop";
    fileLabel.textContent = "Choose file";
    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.accept = ".pdf,.txt,application/pdf,text/plain";
    fileInput.required = true;
    const fileName = document.createElement("span");
    fileName.className = "file-name";
    fileName.textContent = "No file selected";
    fileInput.addEventListener("change", () => {
        fileName.textContent = fileInput.files?.[0]?.name || "No file selected";
    });
    fileLabel.appendChild(fileInput);
    const submitBtn = document.createElement("button");
    submitBtn.type = "submit";
    submitBtn.className = "btn btn-primary";
    submitBtn.textContent = "Submit for analysis";
    form.appendChild(fileLabel);
    form.appendChild(fileName);
    form.appendChild(submitBtn);
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const file = fileInput.files?.[0];
        if (!file)
            return;
        submitBtn.disabled = true;
        submitBtn.textContent = "Analyzing...";
        try {
            const created = await uploadDocument(file);
            showToast(`Entry recorded: ${created.title || created.filename}`);
            await refreshLedger();
            selectDocument(created.id);
        }
        catch (err) {
            showToast(describeError(err), "error");
            submitBtn.disabled = false;
            submitBtn.textContent = "Submit for analysis";
        }
    });
    detailPanel.appendChild(heading);
    detailPanel.appendChild(sub);
    detailPanel.appendChild(form);
}
function renderKeywordList(keywords) {
    const wrap = document.createElement("div");
    wrap.className = "keyword-list";
    if (!keywords || keywords.length === 0) {
        wrap.textContent = "None recorded";
        return wrap;
    }
    keywords.forEach((word) => {
        const tag = document.createElement("span");
        tag.className = "keyword-tag";
        tag.textContent = word;
        wrap.appendChild(tag);
    });
    return wrap;
}
async function renderDetail(doc) {
    detailPanel.innerHTML = "";
    const header = document.createElement("div");
    header.className = "detail-header";
    const seal = document.createElement("span");
    seal.className = "mini-seal mini-seal-large";
    seal.textContent = sealInitials(doc.category);
    const headingWrap = document.createElement("div");
    const heading = document.createElement("h2");
    heading.className = "panel-heading";
    heading.textContent = doc.title || doc.filename;
    const category = document.createElement("p");
    category.className = "panel-subtext";
    category.textContent = doc.category || "Uncategorized";
    headingWrap.appendChild(heading);
    headingWrap.appendChild(category);
    header.appendChild(seal);
    header.appendChild(headingWrap);
    const summary = document.createElement("p");
    summary.className = "detail-summary";
    summary.textContent = doc.summary || "No summary available.";
    const keywordsHeading = document.createElement("h3");
    keywordsHeading.className = "detail-subheading";
    keywordsHeading.textContent = "Keywords";
    const table = document.createElement("dl");
    table.className = "detail-table";
    const rows = [
        ["Filename", doc.filename],
        ["File type", doc.file_type],
        ["File size", formatBytes(doc.file_size)],
        ["Recorded", formatDate(doc.created_at)],
        ["Last updated", formatDate(doc.updated_at)],
        ["Entry ID", doc.id],
    ];
    rows.forEach(([label, value]) => {
        const dt = document.createElement("dt");
        dt.textContent = label;
        const dd = document.createElement("dd");
        dd.textContent = value;
        table.appendChild(dt);
        table.appendChild(dd);
    });
    const actions = document.createElement("div");
    actions.className = "detail-actions";
    const downloadLink = document.createElement("a");
    downloadLink.className = "btn btn-secondary";
    downloadLink.textContent = "Download";
    downloadLink.href = downloadUrl(doc.id);
    downloadLink.setAttribute("download", doc.filename);
    const updateLabel = document.createElement("label");
    updateLabel.className = "btn btn-secondary file-drop";
    updateLabel.textContent = "Replace file";
    const updateInput = document.createElement("input");
    updateInput.type = "file";
    updateInput.accept = ".pdf,.txt,application/pdf,text/plain";
    updateLabel.appendChild(updateInput);
    updateInput.addEventListener("change", async () => {
        const file = updateInput.files?.[0];
        if (!file)
            return;
        updateLabel.textContent = "Replacing...";
        try {
            const updated = await updateDocument(doc.id, file);
            showToast(`Entry updated: ${updated.title || updated.filename}`);
            await refreshLedger();
            selectDocument(updated.id);
        }
        catch (err) {
            showToast(describeError(err), "error");
            updateLabel.textContent = "Replace file";
            updateLabel.appendChild(updateInput);
        }
    });
    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "btn btn-danger";
    deleteBtn.textContent = "Delete entry";
    deleteBtn.addEventListener("click", async () => {
        const confirmed = window.confirm(`Remove "${doc.title || doc.filename}" from the vault? This cannot be undone.`);
        if (!confirmed)
            return;
        deleteBtn.disabled = true;
        deleteBtn.textContent = "Deleting...";
        try {
            await deleteDocument(doc.id);
            showToast("Entry removed from the vault.");
            selectedId = null;
            await refreshLedger();
            renderUploadForm();
        }
        catch (err) {
            showToast(describeError(err), "error");
            deleteBtn.disabled = false;
            deleteBtn.textContent = "Delete entry";
        }
    });
    actions.appendChild(downloadLink);
    actions.appendChild(updateLabel);
    actions.appendChild(deleteBtn);
    detailPanel.appendChild(header);
    detailPanel.appendChild(summary);
    detailPanel.appendChild(keywordsHeading);
    detailPanel.appendChild(renderKeywordList(doc.keywords));
    detailPanel.appendChild(table);
    detailPanel.appendChild(actions);
}
async function selectDocument(id) {
    selectedId = id;
    renderLedger();
    try {
        const doc = await getDocument(id);
        await renderDetail(doc);
    }
    catch (err) {
        showToast(describeError(err), "error");
    }
}
// ---------- data loading ----------
async function refreshLedger() {
    try {
        documents = await listDocuments();
        renderLedger();
    }
    catch (err) {
        showToast(describeError(err), "error");
    }
}
// ---------- wiring ----------
function initApiBaseField() {
    apiBaseInput.value = getApiBase();
    apiBaseInput.addEventListener("change", async () => {
        const value = apiBaseInput.value.trim();
        if (!value)
            return;
        setApiBase(value);
        showToast("Vault address updated.");
        await refreshStatus();
        await refreshLedger();
    });
}
refreshBtn.addEventListener("click", () => {
    void refreshStatus();
    void refreshLedger();
});
newEntryBtn.addEventListener("click", () => {
    renderUploadForm();
});
initApiBaseField();
renderUploadForm();
void refreshStatus();
void refreshLedger();
window.setInterval(() => void refreshStatus(), 20000);
