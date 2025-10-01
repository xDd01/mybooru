const postContainer = document.getElementById("postContainer");

// Получаем ID поста из URL (/post/123)
const postId = window.location.pathname.split("/").pop();

async function loadPost() {
  const res = await fetch(`/api/posts/${postId}`);
  if (!res.ok) {
    postContainer.innerHTML = `<div class="alert alert-danger">Пост не найден</div>`;
    return;
  }

  const post = await res.json();
  renderPost(post);
}

function renderPost(post) {
  let media;
  const fileUrl = `/api/files/${post.filename}`;
  if (post.file_type === "image") {
    media = `<img src="${fileUrl}" class="img-fluid rounded mb-3" alt="post image">`;
  } else {
    media = `<video src="${fileUrl}" class="img-fluid rounded mb-3" controls></video>`;
  }

  const tags = post.tags.map(t => `<span class="badge bg-primary me-1">${t}</span>`).join(" ");

  postContainer.innerHTML = `
    ${media}
    <div class="mb-3">
      <h5>Тэги:</h5>
      <div id="tagsContainer">${tags}</div>
    </div>
    <div class="mb-3">
      <input id="editTagsInput" type="text" class="form-control mb-2" placeholder="Добавьте или измените тэги (через запятую)" value="${post.tags.join(", ")}">
      <button id="saveTagsBtn" class="btn btn-warning">Сохранить тэги</button>
      <button id="deletePostBtn" class="btn btn-danger ms-2">Удалить пост</button>
    </div>
  `;

  document.getElementById("saveTagsBtn").addEventListener("click", saveTags);
  document.getElementById("deletePostBtn").addEventListener("click", deletePost);
}

async function saveTags() {
  const input = document.getElementById("editTagsInput");
  const tags = input.value.split(",").map(t => t.trim()).filter(Boolean);

  const res = await fetch(`/api/posts/${postId}/tags`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tags })
  });

  if (res.ok) {
    alert("Тэги обновлены!");
    loadPost();
  } else {
    alert("Ошибка при обновлении тэгов");
  }
}

async function deletePost() {
  if (!confirm("Удалить пост навсегда?")) return;

  const res = await fetch(`/api/posts/${postId}`, { method: "DELETE" });
  if (res.ok) {
    alert("Пост удалён");
    window.location.href = "/";
  } else {
    alert("Ошибка при удалении поста");
  }
}

loadPost();