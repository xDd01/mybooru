const gallery = document.getElementById('gallery');
const searchForm = document.getElementById('searchForm');
const searchInput = document.getElementById('searchInput');
const suggestionsBox = document.getElementById('suggestions');
const prevPageBtn = document.getElementById('prevPage');
const nextPageBtn = document.getElementById('nextPage');
const pageIndicator = document.getElementById('pageIndicator');
const pageInput = document.getElementById('pageInput');
const goPageBtn = document.getElementById('goPage');
const limitSelect = document.getElementById('limitSelect');

let currentPage = 1;
let currentTag = "";
let totalPages = null;
let currentLimit = 20;

function updateURL(replace = false) {
  const params = new URLSearchParams();
  if (currentTag) params.set("tag", currentTag);
  if (currentPage > 1) params.set("page", currentPage);
  if (currentLimit !== 20) params.set("limit", currentLimit);

  const newUrl = "?" + params.toString();
  if (replace) {
    history.replaceState({}, "", newUrl);
  } else {
    history.pushState({}, "", newUrl);
  }
}

async function loadPosts(tag = currentTag, page = currentPage, replace = false) {
  currentTag = tag;
  currentPage = page;
  updateURL(replace);

  gallery.innerHTML = "";
  const res = await fetch(`/api/posts?tag=${encodeURIComponent(tag)}&page=${page}&limit=${currentLimit}`);
  const data = await res.json();

  data.results.forEach(post => {
    const div = document.createElement("div");
    div.className = "masonry-item";
    
    if (post.file_type === "image") {
      div.innerHTML = `<a href="/post/${post.id}">
                         <img src="/thumbnails/${post.filename}" alt="">
                       </a>`;
    } else {
      div.innerHTML = `<a href="/post/${post.id}">
                         <video src="/uploads/${post.filename}" controls></video>
                       </a>`;
    }
    gallery.appendChild(div);
  });

  prevPageBtn.disabled = currentPage <= 1;
  nextPageBtn.disabled = data.results.length < currentLimit;

  if (data.total) {
    totalPages = Math.ceil(data.total / data.limit);
    pageIndicator.textContent = `Страница ${currentPage} из ${totalPages}`;
  } else {
    totalPages = null;
    pageIndicator.textContent = `Страница ${currentPage}`;
  }

  pageInput.value = currentPage;
}

prevPageBtn.addEventListener("click", () => {
  if (currentPage > 1) {
    loadPosts(currentTag, currentPage - 1);
  }
});
nextPageBtn.addEventListener("click", () => {
  loadPosts(currentTag, currentPage + 1);
});

// Переход на страницу
goPageBtn.addEventListener("click", () => {
  let page = parseInt(pageInput.value);
  if (isNaN(page) || page < 1) return;
  if (totalPages && page > totalPages) page = totalPages;
  loadPosts(currentTag, page);
});

// Поиск
searchForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const tag = searchInput.value.trim();
  loadPosts(tag, 1);
  suggestionsBox.innerHTML = "";
});

// Автоподсказки
searchInput.addEventListener("input", async () => {
  const query = searchInput.value.trim();
  if (query.length < 2) {
    suggestionsBox.innerHTML = "";
    return;
  }

  const res = await fetch(`/api/tags?query=${encodeURIComponent(query)}`);
  const tags = await res.json();

  suggestionsBox.innerHTML = '';
  tags.forEach(tag => {
    const li = document.createElement("li");
    li.className = "list-group-item list-group-item-action";
    li.textContent = tag;
    li.onclick = () => {
      searchInput.value = tag;
      suggestionsBox.innerHTML = "";
      loadPosts(tag, 1);
    };
    suggestionsBox.appendChild(li);
  });
});

document.addEventListener("click", e => {
  if (!searchInput.contains(e.target) && !suggestionsBox.contains(e.target)) {
    suggestionsBox.innerHTML = "";
  }
});

// Читаем параметры из URL при загрузке
window.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  currentTag = params.get("tag") || "";
  currentPage = parseInt(params.get("page") || "1");
  currentLimit = parseInt(params.get("limit") || 20);

  // Приоритет у сохранённого лимита
  const savedLimit = localStorage.getItem("limit");
  if (savedLimit) {
    currentLimit = parseInt(savedLimit);
  }
  limitSelect.value = currentLimit;

  searchInput.value = currentTag;
  loadPosts(currentTag, currentPage, true);
});

// Поддержка кнопок назад/вперёд
window.addEventListener("popstate", () => {
  const params = new URLSearchParams(window.location.search);
  currentTag = params.get("tag") || "";
  currentPage = parseInt(params.get("page") || "1");
  currentLimit = parseInt(params.get("limit") || 20);

  const savedLimit = localStorage.getItem("limit");
  if (savedLimit) {
    currentLimit = parseInt(savedLimit);
  }
  limitSelect.value = currentLimit;

  searchInput.value = currentTag;
  loadPosts(currentTag, currentPage, true);
});

// Обработка изменения лимита
limitSelect.addEventListener("change", () => {
  currentLimit = parseInt(limitSelect.value);
  localStorage.setItem("limit", currentLimit);
  loadPosts(currentTag, 1);
});