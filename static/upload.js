import { BASE_URL } from "./config.js";

const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const preview = document.getElementById("preview");
const uploadForm = document.getElementById("uploadForm");
const uploadStatus = document.getElementById("uploadStatus");
const tagsInput = document.getElementById("tags"); // <input name="tags">
const tagSuggestions = document.createElement("ul"); // контейнер для подсказок

tagSuggestions.className = "list-group position-absolute w-100";
tagSuggestions.style.zIndex = "1000";
tagSuggestions.style.maxHeight = "200px";
tagSuggestions.style.overflowY = "auto";
tagSuggestions.style.display = "none";
tagsInput.parentNode.appendChild(tagSuggestions);

/* ---------------------- DRAG & DROP ---------------------- */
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

/* ---------------------- PREVIEW ---------------------- */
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

/* ---------------------- AUTOCOMPLETE TAGS ---------------------- */
let suggestionTimeout = null;

tagsInput.addEventListener("input", () => {
  clearTimeout(suggestionTimeout);
  suggestionTimeout = setTimeout(loadTagSuggestions, 200);
});

async function loadTagSuggestions() {
  const fullText = tagsInput.value.trim();
  const parts = fullText.split(",");
  const lastPart = parts[parts.length - 1].trim();

  // если последний тег пуст или короче 2 символов — не ищем
  if (!lastPart || lastPart.replace("-", "").length < 2) {
    tagSuggestions.style.display = "none";
    return;
  }

  const isNeg = lastPart.startsWith("-");
  const query = lastPart.replace("-", "");

  try {
    const res = await fetch(`${BASE_URL}/api/tags?query=${encodeURIComponent(query)}`);
    const tags = await res.json();

    tagSuggestions.innerHTML = "";
    if (!tags.length) {
      tagSuggestions.style.display = "none";
      return;
    }

    tags.forEach(tag => {
      const li = document.createElement("li");
      li.className = "list-group-item list-group-item-action";
      li.textContent = tag;
      li.onclick = () => {
        parts[parts.length - 1] = (isNeg ? "-" : "") + tag;
        tagsInput.value = parts.join(", ") + ", ";
        tagSuggestions.style.display = "none";
        tagsInput.focus();
      };
      tagSuggestions.appendChild(li);
    });

    tagSuggestions.style.display = "block";
  } catch (err) {
    console.error("Ошибка при загрузке подсказок тегов:", err);
    tagSuggestions.style.display = "none";
  }
}

// скрывать подсказки при клике вне
document.addEventListener("click", (e) => {
  if (!tagsInput.contains(e.target) && !tagSuggestions.contains(e.target)) {
    tagSuggestions.style.display = "none";
  }
});

/* ---------------------- UPLOAD ---------------------- */
uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const formData = new FormData(uploadForm);
  const res = await fetch(`${BASE_URL}/api/upload`, {
    method: "POST",
    body: formData,
  });

  const data = await res.json();
  if (data.status === "ok") {
    uploadStatus.innerHTML = `
      <span class="text-success">
        ✅ Файл загружен! <a href="/post/${data.id}">Смотреть пост</a>
      </span>`;
    uploadForm.reset();
    preview.innerHTML = "";
  } else if (data.status === "exists") {
    uploadStatus.innerHTML = `
      <span class="text-warning">
        ⚠️ Файл уже существует. <a href="/post/${data.id}">Перейти</a>
      </span>`;
  } else {
    uploadStatus.innerHTML = `
      <span class="text-danger">
        ❌ Ошибка: ${data.detail || "Неизвестная ошибка"}
      </span>`;
  }
});
