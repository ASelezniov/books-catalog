"use strict";

const API = "/api";

const state = {
  books: { page: 1, size: 12, q: "", yearFrom: "", yearTo: "", sort: "title", data: null },
  authors: { page: 1, size: 20, q: "", data: null },
};

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = body && body.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join("; ")
          : "Ошибка запроса";
    throw new Error(message);
  }
  return body;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function plural(n, forms) {
  const abs = Math.abs(n) % 100;
  const last = abs % 10;
  if (abs > 10 && abs < 20) return forms[2];
  if (last > 1 && last < 5) return forms[1];
  if (last === 1) return forms[0];
  return forms[2];
}

function starsHtml(avg) {
  if (avg == null) return '<span class="no-rating">нет оценок</span>';
  const full = Math.round(avg);
  return `<span class="stars">${"★".repeat(full)}${"☆".repeat(5 - full)}</span> <b>${avg.toFixed(1)}</b>`;
}

function toast(message, kind = "success") {
  const root = document.getElementById("toast-root");
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function showModal(html) {
  const root = document.getElementById("modal-root");
  root.innerHTML = `<div class="overlay"><div class="modal">${html}</div></div>`;
  const overlay = root.querySelector(".overlay");
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) closeModal();
  });
  root.querySelectorAll("[data-close]").forEach((btn) => btn.addEventListener("click", closeModal));
  return root.querySelector(".modal");
}

function closeModal() {
  document.getElementById("modal-root").innerHTML = "";
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeModal();
});

function renderPager(el, data, onPage) {
  if (!data || data.pages <= 1) {
    el.innerHTML = "";
    return;
  }
  el.innerHTML = `
    <button class="btn small" data-prev ${data.page <= 1 ? "disabled" : ""}>← Назад</button>
    <span>Стр. ${data.page} из ${data.pages}</span>
    <button class="btn small" data-next ${data.page >= data.pages ? "disabled" : ""}>Вперёд →</button>`;
  el.querySelector("[data-prev]").addEventListener("click", () => onPage(data.page - 1));
  el.querySelector("[data-next]").addEventListener("click", () => onPage(data.page + 1));
}

/* ---------- Книги ---------- */

async function loadBooks() {
  const s = state.books;
  const params = new URLSearchParams({ page: s.page, size: s.size, sort: s.sort });
  if (s.q) params.set("q", s.q);
  if (s.yearFrom) params.set("year_from", s.yearFrom);
  if (s.yearTo) params.set("year_to", s.yearTo);
  try {
    s.data = await api(`/books?${params}`);
  } catch (err) {
    toast(err.message, "error");
    return;
  }
  const grid = document.getElementById("books-grid");
  if (!s.data.items.length) {
    grid.innerHTML = '<div class="empty">Книги не найдены. Попробуйте изменить фильтры или добавьте первую книгу.</div>';
  } else {
    grid.innerHTML = s.data.items.map(bookCardHtml).join("");
    grid.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openBook(Number(btn.dataset.open)))
    );
  }
  renderPager(document.getElementById("books-pager"), s.data, (page) => {
    s.page = page;
    loadBooks();
  });
}

function bookCardHtml(book) {
  const authors = book.authors.map((a) => escapeHtml(a.name)).join(", ");
  return `
    <article class="card">
      <span class="card-year">${book.publication_year}</span>
      <h3>${escapeHtml(book.title)}</h3>
      <p class="card-authors">${authors}</p>
      <div class="card-rating">
        ${starsHtml(book.avg_rating)}
        <span class="rating-count">· ${book.review_count} ${plural(book.review_count, ["рецензия", "рецензии", "рецензий"])}</span>
      </div>
      <button class="btn small" data-open="${book.id}">Подробнее</button>
    </article>`;
}

async function openBook(bookId) {
  let book, reviews;
  try {
    book = await api(`/books/${bookId}`);
    reviews = await api(`/books/${bookId}/reviews?size=100`);
  } catch (err) {
    toast(err.message, "error");
    return;
  }
  const authors = book.authors.map((a) => escapeHtml(a.name)).join(", ");
  const reviewsHtml = reviews.items.length
    ? reviews.items.map(reviewHtml).join("")
    : '<p class="empty">Пока нет рецензий — будьте первым!</p>';

  const modal = showModal(`
    <div class="modal-head">
      <h2>${escapeHtml(book.title)}</h2>
      <button class="close" data-close>×</button>
    </div>
    <div class="meta">${authors} · ${book.publication_year}${book.isbn ? ` · ISBN ${escapeHtml(book.isbn)}` : ""}</div>
    <div class="rating-line">${starsHtml(book.avg_rating)}
      <span class="rating-count">· ${book.review_count} ${plural(book.review_count, ["рецензия", "рецензии", "рецензий"])}</span>
    </div>
    ${book.description ? `<p class="description">${escapeHtml(book.description)}</p>` : ""}
    <div class="modal-actions">
      <button class="btn" id="edit-book">Редактировать</button>
      <button class="btn danger" id="delete-book">Удалить</button>
    </div>
    <h3>Рецензии</h3>
    <div id="reviews-list">${reviewsHtml}</div>
    <h3>Оставить рецензию</h3>
    <form id="review-form">
      <div class="form-row">
        <div class="field">
          <label for="reviewer-name">Ваше имя</label>
          <input id="reviewer-name" required maxlength="120" placeholder="Читатель">
        </div>
        <div class="field">
          <label for="review-rating">Оценка</label>
          <select id="review-rating">
            <option value="5">★★★★★ — отлично</option>
            <option value="4">★★★★☆ — хорошо</option>
            <option value="3">★★★☆☆ — нормально</option>
            <option value="2">★★☆☆☆ — слабо</option>
            <option value="1">★☆☆☆☆ — плохо</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label for="review-text">Текст рецензии</label>
        <textarea id="review-text" required placeholder="Поделитесь впечатлением о книге…"></textarea>
      </div>
      <button class="btn primary" type="submit">Отправить рецензию</button>
    </form>`);

  modal.querySelector("#edit-book").addEventListener("click", () => openBookForm(book));
  modal.querySelector("#delete-book").addEventListener("click", async () => {
    if (!confirm(`Удалить книгу «${book.title}» вместе с рецензиями?`)) return;
    try {
      await api(`/books/${book.id}`, { method: "DELETE" });
      closeModal();
      toast("Книга удалена");
      loadBooks();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  modal.querySelectorAll("[data-delete-review]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      try {
        await api(`/reviews/${btn.dataset.deleteReview}`, { method: "DELETE" });
        toast("Рецензия удалена");
        openBook(bookId);
        loadBooks();
      } catch (err) {
        toast(err.message, "error");
      }
    })
  );

  modal.querySelector("#review-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(`/books/${book.id}/reviews`, {
        method: "POST",
        body: JSON.stringify({
          reviewer_name: modal.querySelector("#reviewer-name").value.trim(),
          rating: Number(modal.querySelector("#review-rating").value),
          text: modal.querySelector("#review-text").value.trim(),
        }),
      });
      toast("Рецензия добавлена");
      openBook(bookId);
      loadBooks();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

function reviewHtml(review) {
  const date = new Date(review.created_at).toLocaleDateString("ru-RU");
  return `
    <div class="review">
      <div class="review-head">
        <span class="review-name">${escapeHtml(review.reviewer_name)}</span>
        <span class="stars">${"★".repeat(review.rating)}${"☆".repeat(5 - review.rating)}</span>
        <span class="review-date">${date}</span>
        <button class="btn small danger" data-delete-review="${review.id}">Удалить</button>
      </div>
      <p class="review-text">${escapeHtml(review.text)}</p>
    </div>`;
}

async function openBookForm(book = null) {
  let authors;
  try {
    authors = await api("/authors?size=100");
  } catch (err) {
    toast(err.message, "error");
    return;
  }
  const checkedIds = new Set(book ? book.authors.map((a) => a.id) : []);

  const modal = showModal(`
    <div class="modal-head">
      <h2>${book ? "Редактирование книги" : "Новая книга"}</h2>
      <button class="close" data-close>×</button>
    </div>
    <form id="book-form">
      <div class="field">
        <label for="book-title">Название</label>
        <input id="book-title" required maxlength="300" value="${escapeHtml(book?.title ?? "")}">
      </div>
      <div class="form-row">
        <div class="field">
          <label for="book-year">Год издания</label>
          <input id="book-year" type="number" required min="1450" max="2100" value="${book?.publication_year ?? ""}">
        </div>
        <div class="field">
          <label for="book-isbn">ISBN (необязательно)</label>
          <input id="book-isbn" maxlength="20" value="${escapeHtml(book?.isbn ?? "")}">
        </div>
      </div>
      <div class="field">
        <label for="book-description">Описание</label>
        <textarea id="book-description">${escapeHtml(book?.description ?? "")}</textarea>
      </div>
      <div class="field">
        <label>Авторы (отметьте хотя бы одного)</label>
        <div class="authors-check" id="authors-check"></div>
        <div class="inline-add">
          <input id="new-author-name" maxlength="200" placeholder="Новый автор: имя">
          <button class="btn" type="button" id="add-author-inline">Добавить автора</button>
        </div>
      </div>
      <div class="form-actions">
        <button class="btn primary" type="submit">${book ? "Сохранить" : "Создать книгу"}</button>
        <button class="btn" type="button" data-close>Отмена</button>
      </div>
    </form>`);

  function renderAuthorChecks() {
    const box = modal.querySelector("#authors-check");
    if (!authors.items.length) {
      box.innerHTML = '<span class="no-rating">Авторов пока нет — добавьте первого ниже.</span>';
      return;
    }
    box.innerHTML = authors.items
      .map(
        (a) => `
        <label><input type="checkbox" name="author_ids" value="${a.id}" ${checkedIds.has(a.id) ? "checked" : ""}>
        ${escapeHtml(a.name)}</label>`
      )
      .join("");
  }
  renderAuthorChecks();

  modal.querySelector("#add-author-inline").addEventListener("click", async () => {
    const input = modal.querySelector("#new-author-name");
    const name = input.value.trim();
    if (!name) return;
    try {
      const created = await api("/authors", { method: "POST", body: JSON.stringify({ name }) });
      authors = await api("/authors?size=100");
      checkedIds.add(created.id);
      input.value = "";
      renderAuthorChecks();
      toast(`Автор «${created.name}» добавлен`);
    } catch (err) {
      toast(err.message, "error");
    }
  });

  modal.querySelector("#book-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const authorIds = [...modal.querySelectorAll('input[name="author_ids"]:checked')].map((c) =>
      Number(c.value)
    );
    if (!authorIds.length) {
      toast("Отметьте хотя бы одного автора", "error");
      return;
    }
    const payload = {
      title: modal.querySelector("#book-title").value.trim(),
      publication_year: Number(modal.querySelector("#book-year").value),
      isbn: modal.querySelector("#book-isbn").value.trim() || null,
      description: modal.querySelector("#book-description").value.trim() || null,
      author_ids: authorIds,
    };
    try {
      if (book) {
        await api(`/books/${book.id}`, { method: "PATCH", body: JSON.stringify(payload) });
        toast("Книга обновлена");
      } else {
        await api("/books", { method: "POST", body: JSON.stringify(payload) });
        toast("Книга добавлена");
      }
      closeModal();
      loadBooks();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

/* ---------- Авторы ---------- */

async function loadAuthors() {
  const s = state.authors;
  const params = new URLSearchParams({ page: s.page, size: s.size });
  if (s.q) params.set("q", s.q);
  try {
    s.data = await api(`/authors?${params}`);
  } catch (err) {
    toast(err.message, "error");
    return;
  }
  const list = document.getElementById("authors-list");
  if (!s.data.items.length) {
    list.innerHTML = '<div class="empty">Авторы не найдены.</div>';
  } else {
    list.innerHTML = s.data.items
      .map(
        (a) => `
        <div class="author-row">
          <div class="author-info">
            <div class="author-name">${escapeHtml(a.name)}
              <span class="chip">${a.book_count} ${plural(a.book_count, ["книга", "книги", "книг"])}</span>
            </div>
            ${a.bio ? `<div class="author-bio">${escapeHtml(a.bio)}</div>` : ""}
          </div>
          <div class="row-actions">
            <button class="btn small" data-edit="${a.id}">Изменить</button>
            <button class="btn small danger" data-delete="${a.id}">Удалить</button>
          </div>
        </div>`
      )
      .join("");
    list.querySelectorAll("[data-edit]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const author = s.data.items.find((a) => a.id === Number(btn.dataset.edit));
        openAuthorForm(author);
      })
    );
    list.querySelectorAll("[data-delete]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const author = s.data.items.find((a) => a.id === Number(btn.dataset.delete));
        if (!confirm(`Удалить автора «${author.name}»?`)) return;
        try {
          await api(`/authors/${author.id}`, { method: "DELETE" });
          toast("Автор удалён");
          loadAuthors();
        } catch (err) {
          toast(err.message, "error");
        }
      })
    );
  }
  renderPager(document.getElementById("authors-pager"), s.data, (page) => {
    s.page = page;
    loadAuthors();
  });
}

function openAuthorForm(author = null) {
  const modal = showModal(`
    <div class="modal-head">
      <h2>${author ? "Редактирование автора" : "Новый автор"}</h2>
      <button class="close" data-close>×</button>
    </div>
    <form id="author-form">
      <div class="field">
        <label for="author-name">Имя</label>
        <input id="author-name" required maxlength="200" value="${escapeHtml(author?.name ?? "")}">
      </div>
      <div class="field">
        <label for="author-bio">Биография</label>
        <textarea id="author-bio">${escapeHtml(author?.bio ?? "")}</textarea>
      </div>
      <div class="form-actions">
        <button class="btn primary" type="submit">${author ? "Сохранить" : "Создать автора"}</button>
        <button class="btn" type="button" data-close>Отмена</button>
      </div>
    </form>`);

  modal.querySelector("#author-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      name: modal.querySelector("#author-name").value.trim(),
      bio: modal.querySelector("#author-bio").value.trim() || null,
    };
    try {
      if (author) {
        await api(`/authors/${author.id}`, { method: "PATCH", body: JSON.stringify(payload) });
        toast("Автор обновлён");
      } else {
        await api("/authors", { method: "POST", body: JSON.stringify(payload) });
        toast("Автор добавлен");
      }
      closeModal();
      loadAuthors();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

/* ---------- Навигация и события ---------- */

document.querySelectorAll(".tab").forEach((tab) =>
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    const isBooks = tab.dataset.tab === "books";
    document.getElementById("books-view").hidden = !isBooks;
    document.getElementById("authors-view").hidden = isBooks;
    if (isBooks) loadBooks();
    else loadAuthors();
  })
);

document.getElementById("add-book-btn").addEventListener("click", () => openBookForm());
document.getElementById("add-author-btn").addEventListener("click", () => openAuthorForm());

function debounce(fn, delay) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

document.getElementById("search").addEventListener(
  "input",
  debounce((e) => {
    state.books.q = e.target.value.trim();
    state.books.page = 1;
    loadBooks();
  }, 300)
);

document.getElementById("year-from").addEventListener(
  "input",
  debounce((e) => {
    state.books.yearFrom = e.target.value;
    state.books.page = 1;
    loadBooks();
  }, 400)
);

document.getElementById("year-to").addEventListener(
  "input",
  debounce((e) => {
    state.books.yearTo = e.target.value;
    state.books.page = 1;
    loadBooks();
  }, 400)
);

document.getElementById("sort").addEventListener("change", (e) => {
  state.books.sort = e.target.value;
  state.books.page = 1;
  loadBooks();
});

document.getElementById("author-search").addEventListener(
  "input",
  debounce((e) => {
    state.authors.q = e.target.value.trim();
    state.authors.page = 1;
    loadAuthors();
  }, 300)
);

loadBooks();
