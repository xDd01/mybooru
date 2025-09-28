const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const preview = document.getElementById("preview");
const uploadForm = document.getElementById("uploadForm");
const uploadStatus = document.getElementById("uploadStatus");

// --- Drag & Drop ---
dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");

  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    showPreview(fileInput.files[0]);
  }
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) {
    showPreview(fileInput.files[0]);
  }
});

// --- Preview ---
function showPreview(file) {
  preview.innerHTML = "";
  const ext = file.name.split(".").pop().toLowerCase();

  if (["png", "jpg", "jpeg", "gif"].includes(ext)) {
    const img = document.createElement("img");
    img.src = URL.createObjectURL(file);
    preview.appendChild(img);
  } else if (["mp4", "webm"].includes(ext)) {
    const video = document.createElement("video");
    video.src = URL.createObjectURL(file);
    video.controls = true;
    preview.appendChild(video);
  } else {
    preview.textContent = "Формат не поддерживается для предпросмотра.";
  }
}

// --- Upload ---
uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const formData = new FormData(uploadForm);
  const res = await fetch("/api/upload", {
    method: "POST",
    body: formData,
  });

  const data = await res.json();
  if (data.status === "ok") {
    uploadStatus.innerHTML = `<span class="text-success">Файл загружен! <a href="/post/${data.id}">Смотреть пост</a></span>`;
    uploadForm.reset();
    preview.innerHTML = "";
  } else if (data.status === "exists") {
    uploadStatus.innerHTML = `<span class="text-warning">Файл уже существует. <a href="/post/${data.id}">Перейти</a></span>`;
  } else {
    uploadStatus.innerHTML = `<span class="text-danger">Ошибка: ${data.detail || "Неизвестная ошибка"}</span>`;
  }
});