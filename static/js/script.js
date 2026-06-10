/**
 * script.js – Client-side interactivity for Engineering Study Assistant.
 *
 * Handles: drag-and-drop uploads, file list management, upload progress,
 * AJAX question submission, and answer rendering.
 */

// ═════════════════════════════════════════════════
// DOM references
// ═════════════════════════════════════════════════
const subjectInput = document.getElementById("subject-input");
const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("file-input");
const fileList = document.getElementById("file-list");
const uploadBtn = document.getElementById("upload-btn");
const uploadProgress = document.getElementById("upload-progress");
const progressFill = document.getElementById("progress-fill");
const progressText = document.getElementById("progress-text");
const uploadResults = document.getElementById("upload-results");
const questionInput = document.getElementById("question-input");
const askBtn = document.getElementById("ask-btn");
const answerSection = document.getElementById("answer-section");
const loading = document.getElementById("loading");
const answerContent = document.getElementById("answer-content");
const answerText = document.getElementById("answer-text");
const answerImages = document.getElementById("answer-images");
const imageGrid = document.getElementById("image-grid");
const answerSources = document.getElementById("answer-sources");
const sourceList = document.getElementById("source-list");

// Selected files (DataTransfer lets us add/remove individual files)
let selectedFiles = new DataTransfer();

// ═════════════════════════════════════════════════
// Toast notifications
// ═════════════════════════════════════════════════
function showToast(message, type = "success", duration = 4000) {
    let container = document.querySelector(".toast-container");
    if (!container) {
        container = document.createElement("div");
        container.className = "toast-container";
        document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(30px)";
        toast.style.transition = "all 0.3s ease";
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// ═════════════════════════════════════════════════
// File type icons
// ═════════════════════════════════════════════════
function fileIcon(name) {
    const ext = name.split(".").pop().toLowerCase();
    const icons = {
        pdf: "📕", docx: "📘", pptx: "📙", txt: "📄",
        jpg: "🖼️", jpeg: "🖼️", png: "🖼️",
    };
    return icons[ext] || "📎";
}

function formatBytes(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / 1048576).toFixed(1) + " MB";
}

// ═════════════════════════════════════════════════
// Drag & drop + file selection
// ═════════════════════════════════════════════════
dropzone.addEventListener("click", () => fileInput.click());

dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("drag-over");
});

dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("drag-over");
});

dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag-over");
    addFiles(e.dataTransfer.files);
});

fileInput.addEventListener("change", () => {
    addFiles(fileInput.files);
    fileInput.value = ""; // reset so same file can be selected again
});

function addFiles(files) {
    for (const file of files) {
        selectedFiles.items.add(file);
    }
    renderFileList();
}

function removeFile(index) {
    const dt = new DataTransfer();
    const files = selectedFiles.files;
    for (let i = 0; i < files.length; i++) {
        if (i !== index) dt.items.add(files[i]);
    }
    selectedFiles = dt;
    renderFileList();
}

function renderFileList() {
    fileList.innerHTML = "";
    const files = selectedFiles.files;

    uploadBtn.disabled = files.length === 0;

    for (let i = 0; i < files.length; i++) {
        const item = document.createElement("div");
        item.className = "file-item";
        item.innerHTML = `
            <span class="file-item-name">${fileIcon(files[i].name)} ${files[i].name}</span>
            <span class="file-item-size">${formatBytes(files[i].size)}</span>
            <button class="file-item-remove" data-idx="${i}" title="Remove">✕</button>
        `;
        fileList.appendChild(item);
    }

    // Attach remove handlers
    fileList.querySelectorAll(".file-item-remove").forEach((btn) => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            removeFile(parseInt(btn.dataset.idx, 10));
        });
    });
}

// ═════════════════════════════════════════════════
// Upload & process
// ═════════════════════════════════════════════════
uploadBtn.addEventListener("click", async () => {
    const subject = subjectInput.value.trim();
    if (!subject) {
        showToast("Please enter a subject name first.", "warning");
        subjectInput.focus();
        return;
    }

    if (selectedFiles.files.length === 0) {
        showToast("Please select at least one file.", "warning");
        return;
    }

    // Build FormData
    const formData = new FormData();
    formData.append("subject", subject);
    for (const file of selectedFiles.files) {
        formData.append("files", file);
    }

    // Show progress
    uploadBtn.disabled = true;
    uploadProgress.classList.remove("hidden");
    uploadResults.classList.add("hidden");
    progressFill.style.width = "10%";
    progressText.textContent = "Uploading files…";

    try {
        // Simulate incremental progress
        let progress = 10;
        const progressInterval = setInterval(() => {
            if (progress < 85) {
                progress += Math.random() * 8;
                progressFill.style.width = Math.min(progress, 85) + "%";
            }
        }, 500);

        progressText.textContent = "Processing and embedding documents…";

        const response = await fetch("/upload", {
            method: "POST",
            body: formData,
        });

        clearInterval(progressInterval);
        progressFill.style.width = "100%";

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Upload failed");
        }

        // Show results
        progressText.textContent = "Done!";
        setTimeout(() => uploadProgress.classList.add("hidden"), 1000);

        renderUploadResults(data);
        showToast(`${data.total_chunks} chunks stored for "${data.subject}"`, "success");

        // Clear file list
        selectedFiles = new DataTransfer();
        renderFileList();

    } catch (err) {
        progressFill.style.width = "0%";
        uploadProgress.classList.add("hidden");
        showToast(err.message, "error");
    } finally {
        uploadBtn.disabled = selectedFiles.files.length === 0;
    }
});

function renderUploadResults(data) {
    uploadResults.classList.remove("hidden");
    let html = `<h3>✅ Processing Complete</h3>
                <p style="margin-bottom: 0.75rem; color: var(--text-muted); font-size: 0.875rem;">
                    Subject: <strong style="color: var(--accent-secondary);">${data.subject}</strong> ·
                    Total chunks: <strong>${data.total_chunks}</strong>
                </p>`;

    for (const file of data.files) {
        let icon = "✅";
        let detail = `${file.chunks} chunks`;
        if (file.images) detail += `, ${file.images} images`;

        if (file.status === "error") {
            icon = "❌";
            detail = file.reason;
        } else if (file.status === "warning") {
            icon = "⚠️";
            detail = file.reason;
        } else if (file.status === "skipped") {
            icon = "⏭️";
            detail = file.reason;
        }

        html += `<div class="result-item">
                    <span class="status-icon">${icon}</span>
                    <span>${file.filename} — ${detail}</span>
                 </div>`;
    }

    uploadResults.innerHTML = html;
}

// ═════════════════════════════════════════════════
// Ask a question
// ═════════════════════════════════════════════════
askBtn.addEventListener("click", askQuestion);

questionInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        askQuestion();
    }
});

async function askQuestion() {
    const subject = subjectInput.value.trim();
    const question = questionInput.value.trim();

    if (!subject) {
        showToast("Please enter a subject name.", "warning");
        subjectInput.focus();
        return;
    }
    if (!question) {
        showToast("Please type a question.", "warning");
        questionInput.focus();
        return;
    }

    // Show answer section with loading
    answerSection.classList.remove("hidden");
    loading.classList.remove("hidden");
    answerContent.style.display = "none";
    askBtn.disabled = true;

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ subject, question }),
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Failed to get answer");
        }

        renderAnswer(data);

    } catch (err) {
        answerText.textContent = err.message;
        answerImages.classList.add("hidden");
        answerSources.classList.add("hidden");
        answerContent.style.display = "block";
    } finally {
        loading.classList.add("hidden");
        askBtn.disabled = false;
    }
}

function renderAnswer(data) {
    // Format answer text – convert markdown-like bold and bullet formatting
    let formatted = data.answer
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/^\* /gm, "• ")
        .replace(/\n/g, "<br>");
    answerText.innerHTML = formatted;

    // Images – show at most 6 relevant diagrams
    const MAX_IMAGES = 6;
    if (data.images && data.images.length > 0) {
        answerImages.classList.remove("hidden");
        const shownImages = data.images.slice(0, MAX_IMAGES);
        imageGrid.innerHTML = "";
        shownImages.forEach((src, idx) => {
            const wrapper = document.createElement("div");
            wrapper.className = "image-card";
            const img = document.createElement("img");
            img.src = src;
            img.alt = `Diagram ${idx + 1}`;
            img.loading = "lazy";
            const caption = document.createElement("span");
            caption.className = "image-caption";
            caption.textContent = `Figure ${idx + 1}`;
            wrapper.appendChild(img);
            wrapper.appendChild(caption);
            imageGrid.appendChild(wrapper);
        });
        if (data.images.length > MAX_IMAGES) {
            const more = document.createElement("p");
            more.style.cssText = "grid-column:1/-1;text-align:center;color:var(--text-muted);font-size:0.85rem;margin-top:0.5rem;";
            more.textContent = `Showing ${MAX_IMAGES} of ${data.images.length} extracted images.`;
            imageGrid.appendChild(more);
        }
    } else {
        answerImages.classList.add("hidden");
    }

    // Sources
    if (data.sources && data.sources.length > 0) {
        answerSources.classList.remove("hidden");
        sourceList.innerHTML = "";
        for (const source of data.sources) {
            const li = document.createElement("li");
            li.textContent = `📎 ${source}`;
            sourceList.appendChild(li);
        }
    } else {
        answerSources.classList.add("hidden");
    }

    answerContent.style.display = "block";

    // Smooth scroll to answer
    answerSection.scrollIntoView({ behavior: "smooth", block: "start" });
}
