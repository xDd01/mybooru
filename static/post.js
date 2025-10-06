const postContainer = document.getElementById("postContainer");
const postId = window.location.pathname.split("/").pop();

async function loadPost() {
  const res = await fetch(`${BASE_URL}/api/posts/${postId}`);
  if (!res.ok) {
    postContainer.innerHTML = `<div class="alert alert-danger">Пост не найден</div>`;
    return;
  }

  const post = await res.json();
  renderPost(post);
}

function renderPost(post) {
  const fileUrl = `${BASE_URL}/api/files/${post.filename}`;
  let media;

  if (post.file_type === "image") {
    media = `<img src="${fileUrl}" id="auto_size_image" class="rounded mb-3" alt="post image">`;
  } else {
    media = `<video src="${fileUrl}" id="auto_size_image" class="rounded mb-3" controls></video>`;
  }

  const tags = post.tags
    .map((t) => `<span class="badge bg-primary me-1">${t}</span>`)
    .join(" ");

  postContainer.innerHTML = `
    ${media}
    <div class="mb-3">
      <h5>Тэги:</h5>
      <div id="tagsContainer">${tags}</div>
    </div>
    <div class="mb-3 position-relative">
      <input id="editTagsInput" type="text" class="form-control mb-2"
        placeholder="Добавьте или измените тэги (через запятую)"
        value="${post.tags.join(", ")}">
      <ul id="tagSuggestions"
          class="list-group position-absolute w-100"
          style="z-index:1000; max-height:200px; overflow-y:auto; display:none;">
      </ul>
      <button id="saveTagsBtn" class="btn btn-warning mt-2">Сохранить тэги</button>
      <button id="deletePostBtn" class="btn btn-danger mt-2 ms-2">Удалить пост</button>
    </div>
  `;

  document.getElementById("saveTagsBtn").addEventListener("click", saveTags);
  document.getElementById("deletePostBtn").addEventListener("click", deletePost);
  setupTagAutocomplete();
}

/* ---------------------- Сохранение тегов ---------------------- */
async function saveTags() {
  const input = document.getElementById("editTagsInput");
  const tags = input.value
    .split(",")
    .map(t => t.trim().toLowerCase())
    .filter(Boolean);

  if (tags.length === 0) {
    alert("⚠️ Укажите хотя бы один тэг.");
    return;
  }

  try {
    const res = await fetch(`${BASE_URL}/api/posts/${postId}/tags`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(tags) // 👈 отправляем массив, не объект
    });

    if (res.ok) {
      alert("✅ Тэги обновлены!");
      await loadPost();
    } else {
      const err = await res.json().catch(() => null);
      console.error("Ошибка PUT /tags", res.status, err);
      alert(`❌ Ошибка при обновлении тэгов: ${err?.detail || res.status}`);
    }
  } catch (error) {
    console.error("Ошибка при запросе:", error);
    alert("🚨 Ошибка сети или сервера при обновлении тэгов.");
  }
}

/* ---------------------- Удаление поста ---------------------- */
async function deletePost() {
  if (!confirm("Удалить пост навсегда?")) return;

  const res = await fetch(`${BASE_URL}/api/posts/${postId}`, { method: "DELETE" });
  if (res.ok) {
    alert("🗑️ Пост удалён");
    window.location.href = "/";
  } else {
    alert("❌ Ошибка при удалении поста");
  }
}

/* ---------------------- Автоподсказки тегов ---------------------- */
function setupTagAutocomplete() {
  const input = document.getElementById("editTagsInput");
  const suggestionBox = document.getElementById("tagSuggestions");
  let suggestionTimeout = null;

  input.addEventListener("input", () => {
    clearTimeout(suggestionTimeout);
    suggestionTimeout = setTimeout(() => loadTagSuggestions(input, suggestionBox), 200);
  });

  document.addEventListener("click", (e) => {
    if (!input.contains(e.target) && !suggestionBox.contains(e.target)) {
      suggestionBox.style.display = "none";
    }
  });
}

async function loadTagSuggestions(input, suggestionBox) {
  const fullText = input.value.trim();
  const parts = fullText.split(",");
  const lastPart = parts[parts.length - 1].trim();

  if (!lastPart || lastPart.replace("-", "").length < 2) {
    suggestionBox.style.display = "none";
    return;
  }

  const isNeg = lastPart.startsWith("-");
  const query = lastPart.replace("-", "");

  try {
    const res = await fetch(`${BASE_URL}/api/tags?query=${encodeURIComponent(query)}`);
    const tags = await res.json();

    suggestionBox.innerHTML = "";
    if (!tags.length) {
      suggestionBox.style.display = "none";
      return;
    }

    tags.forEach((tag) => {
      const li = document.createElement("li");
      li.className = "list-group-item list-group-item-action";
      li.textContent = tag;
      li.onclick = () => {
        parts[parts.length - 1] = (isNeg ? "-" : "") + tag;
        input.value = parts.join(", ") + ", ";
        suggestionBox.style.display = "none";
        input.focus();
      };
      suggestionBox.appendChild(li);
    });

    suggestionBox.style.display = "block";
  } catch (err) {
    console.error("Ошибка при загрузке подсказок тегов:", err);
    suggestionBox.style.display = "none";
  }
}

/* ---------------------- Инициализация ---------------------- */
loadPost();