(() => {
  const RATING_MAP = {
    "did not like it": 1,
    "it was ok": 2,
    "liked it": 3,
    "really liked it": 4,
    "it was amazing": 5,
  };

  const TIMELINE_FILTERS = [
    { id: "all", label: "All" },
    { id: "rated a book", label: "Rated" },
    { id: "is currently reading", label: "Reading" },
    { id: "wants to read", label: "Want to read" },
    { id: "added a quote", label: "Quotes" },
  ];

  const state = {
    config: { shelves: [], has_quotes: false, has_timeline: false },
    activeView: "shelves",
    activeShelf: null,
    books: [],
    selectedTag: null,
    searchQuery: "",
    sortBy: "default",
    timeline: [],
    timelineLoaded: false,
    timelineFilter: "all",
  };

  const el = {
    themeToggle: document.getElementById("theme-toggle"),
    refreshBtn: document.getElementById("refresh-btn"),
    quoteBanner: document.getElementById("quote-banner"),
    quoteText: document.getElementById("quote-text"),
    quoteAuthor: document.getElementById("quote-author"),
    quoteRefresh: document.getElementById("quote-refresh"),
    tabShelves: document.getElementById("tab-shelves"),
    tabTimeline: document.getElementById("tab-timeline"),
    panelShelves: document.getElementById("panel-shelves"),
    panelTimeline: document.getElementById("panel-timeline"),
    shelfPills: document.getElementById("shelf-pills"),
    customShelfForm: document.getElementById("custom-shelf-form"),
    customShelfInput: document.getElementById("custom-shelf-input"),
    bookSearch: document.getElementById("book-search"),
    bookSort: document.getElementById("book-sort"),
    shelfCount: document.getElementById("shelf-count"),
    tagFilters: document.getElementById("tag-filters"),
    shelvesStatus: document.getElementById("shelves-status"),
    booksGrid: document.getElementById("books-grid"),
    timelineFilters: document.getElementById("timeline-filters"),
    timelineCount: document.getElementById("timeline-count"),
    timelineStatus: document.getElementById("timeline-status"),
    timelineList: document.getElementById("timeline-list"),
  };

  function safeUrl(value) {
    if (!value || typeof value !== "string") return null;
    try {
      const parsed = new URL(value, window.location.origin);
      return parsed.protocol === "http:" || parsed.protocol === "https:"
        ? parsed.href
        : null;
    } catch {
      return null;
    }
  }

  function formatShelfName(slug) {
    return slug
      .split("-")
      .filter(Boolean)
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(" ");
  }

  function ratingToScore(rating) {
    if (!rating) return 0;
    const normalized = String(rating).trim().toLowerCase();
    if (normalized in RATING_MAP) return RATING_MAP[normalized];
    const numeric = Number.parseFloat(normalized);
    if (Number.isFinite(numeric) && numeric >= 1 && numeric <= 5) {
      return Math.round(numeric);
    }
    return 0;
  }

  function createStars(rating) {
    const score = ratingToScore(rating);
    const row = document.createElement("div");
    row.className = "rating-row";

    if (score > 0) {
      const stars = document.createElement("span");
      stars.className = "stars";
      stars.setAttribute("aria-label", `${score} out of 5 stars`);
      for (let i = 1; i <= 5; i += 1) {
        const star = document.createElement("span");
        star.className = i <= score ? "filled" : "empty";
        star.textContent = "★";
        stars.appendChild(star);
      }
      row.appendChild(stars);
    }

    const label = document.createElement("span");
    label.textContent = rating;
    row.appendChild(label);
    return row;
  }

  function createCover(coverUrl, title, extraClass = "") {
    const wrap = document.createElement("div");
    wrap.className = extraClass ? `cover-wrap ${extraClass}` : "cover-wrap";

    const fallback = () => {
      wrap.innerHTML = "";
      const box = document.createElement("div");
      box.className = "cover-fallback";
      box.textContent = title || "No cover";
      wrap.appendChild(box);
    };

    const validCover = safeUrl(coverUrl);
    if (!validCover) {
      fallback();
      return wrap;
    }

    const img = document.createElement("img");
    img.src = validCover;
    img.alt = title ? `Cover of ${title}` : "Book cover";
    img.loading = "lazy";
    img.addEventListener("error", fallback, { once: true });
    wrap.appendChild(img);
    return wrap;
  }

  function createLinkOrText(text, url) {
    const validHref = safeUrl(url);
    if (!validHref) {
      const span = document.createElement("span");
      span.textContent = text;
      return span;
    }
    const link = document.createElement("a");
    link.href = validHref;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = text;
    return link;
  }

  function showStatus(container, message, options = {}) {
    container.innerHTML = "";
    container.hidden = false;
    container.className = options.isError ? "status-box error" : "status-box";

    const text = document.createElement("p");
    text.style.margin = "0";
    text.textContent = message;
    container.appendChild(text);

    if (options.onRetry) {
      const retry = document.createElement("button");
      retry.type = "button";
      retry.className = "btn btn-subtle";
      retry.textContent = "Try again";
      retry.addEventListener("click", options.onRetry);
      container.appendChild(retry);
    }
  }

  function hideStatus(container) {
    container.hidden = true;
    container.innerHTML = "";
  }

  function renderSkeletons(container, count = 6) {
    container.innerHTML = "";
    for (let i = 0; i < count; i += 1) {
      const sk = document.createElement("div");
      sk.className = "skeleton-card";
      sk.setAttribute("aria-hidden", "true");
      container.appendChild(sk);
    }
  }

  async function fetchJson(url) {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Request failed (${response.status})`);
    }
    return response.json();
  }

  function initTheme() {
    const saved = localStorage.getItem("gr-theme");
    const prefersDark =
      window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches;
    const theme = saved || (prefersDark ? "dark" : "light");
    applyTheme(theme);

    el.themeToggle.addEventListener("click", () => {
      const next =
        document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("gr-theme", next);
      applyTheme(next);
    });
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    el.themeToggle.textContent = theme === "dark" ? "Light mode" : "Dark mode";
  }

  function setView(view) {
    state.activeView = view;
    const isShelves = view === "shelves";
    el.tabShelves.classList.toggle("active", isShelves);
    el.tabShelves.setAttribute("aria-selected", String(isShelves));
    el.panelShelves.hidden = !isShelves;

    el.tabTimeline.classList.toggle("active", !isShelves);
    el.tabTimeline.setAttribute("aria-selected", String(!isShelves));
    el.panelTimeline.hidden = isShelves;

    if (!isShelves && !state.timelineLoaded) {
      loadTimeline();
    }
  }

  async function loadQuote() {
    if (!state.config.has_quotes) {
      el.quoteBanner.hidden = true;
      return;
    }
    el.quoteBanner.hidden = false;
    el.quoteText.textContent = "Loading quote…";
    el.quoteAuthor.textContent = "";
    el.quoteRefresh.disabled = true;

    try {
      const data = await fetchJson("/quote");
      const quote = data.quote || {};
      if (!quote.quote) {
        el.quoteText.textContent = "No quote available right now.";
        el.quoteAuthor.textContent = "";
      } else {
        el.quoteText.textContent = `“${quote.quote}”`;
        el.quoteAuthor.innerHTML = "";
        if (quote.author) {
          el.quoteAuthor.append("— ");
          el.quoteAuthor.appendChild(createLinkOrText(quote.author, quote.url));
        }
      }
    } catch {
      el.quoteText.textContent = "Could not load quote from Goodreads.";
      el.quoteAuthor.textContent = "";
    } finally {
      el.quoteRefresh.disabled = false;
    }
  }

  function renderShelfPills() {
    el.shelfPills.innerHTML = "";
    for (const shelf of state.config.shelves) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        shelf === state.activeShelf ? "pill-btn active" : "pill-btn";
      btn.textContent = formatShelfName(shelf);
      btn.addEventListener("click", () => loadShelf(shelf));
      el.shelfPills.appendChild(btn);
    }
  }

  async function loadShelf(shelfName) {
    const slug = shelfName.trim().toLowerCase().replace(/\s+/g, "-");
    if (!slug) return;

    if (!state.config.shelves.includes(slug)) {
      state.config.shelves.push(slug);
    }
    state.activeShelf = slug;
    state.selectedTag = null;
    renderShelfPills();

    hideStatus(el.shelvesStatus);
    el.tagFilters.hidden = true;
    el.shelfCount.hidden = true;
    renderSkeletons(el.booksGrid);

    try {
      const data = await fetchJson(`/shelf/${encodeURIComponent(slug)}`);
      state.books = Array.isArray(data.books) ? data.books : [];
      renderTagFilters();
      renderBooks();
    } catch (err) {
      el.booksGrid.innerHTML = "";
      el.shelfCount.hidden = true;
      showStatus(
        el.shelvesStatus,
        `Could not load shelf “${slug}”. Verify SHELF_${slug.toUpperCase().replace(/-/g, "_")} is set and Goodreads is reachable. (${err.message})`,
        { isError: true, onRetry: () => loadShelf(slug) },
      );
    }
  }

  function renderTagFilters() {
    const counts = new Map();
    for (const book of state.books) {
      if (!Array.isArray(book.tags)) continue;
      for (const tag of book.tags) {
        counts.set(tag, (counts.get(tag) || 0) + 1);
      }
    }
    const tags = Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .slice(0, 14);

    if (tags.length === 0) {
      el.tagFilters.hidden = true;
      el.tagFilters.innerHTML = "";
      return;
    }

    el.tagFilters.hidden = false;
    el.tagFilters.innerHTML = "";

    const allBtn = document.createElement("button");
    allBtn.type = "button";
    allBtn.className =
      state.selectedTag === null ? "tag-pill active" : "tag-pill";
    allBtn.textContent = "All tags";
    allBtn.addEventListener("click", () => {
      state.selectedTag = null;
      renderTagFilters();
      renderBooks();
    });
    el.tagFilters.appendChild(allBtn);

    for (const [tag, count] of tags) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        state.selectedTag === tag ? "tag-pill active" : "tag-pill";
      btn.textContent = `${tag} (${count})`;
      btn.addEventListener("click", () => {
        state.selectedTag = state.selectedTag === tag ? null : tag;
        renderTagFilters();
        renderBooks();
      });
      el.tagFilters.appendChild(btn);
    }
  }

  function getFilteredBooks() {
    const q = state.searchQuery.trim().toLowerCase();
    let list = state.books.filter((book) => {
      if (state.selectedTag) {
        const tags = Array.isArray(book.tags) ? book.tags : [];
        if (!tags.includes(state.selectedTag)) return false;
      }
      if (!q) return true;
      const haystack = [
        book.title || "",
        book.author || "",
        ...(Array.isArray(book.tags) ? book.tags : []),
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });

    if (state.sortBy === "title") {
      list = [...list].sort((a, b) =>
        (a.title || "").localeCompare(b.title || ""),
      );
    } else if (state.sortBy === "author") {
      list = [...list].sort((a, b) =>
        (a.author || "").localeCompare(b.author || ""),
      );
    } else if (state.sortBy === "rating") {
      list = [...list].sort(
        (a, b) => ratingToScore(b.rating) - ratingToScore(a.rating),
      );
    }
    return list;
  }

  function renderBooks() {
    const filtered = getFilteredBooks();
    el.booksGrid.innerHTML = "";

    el.shelfCount.hidden = false;
    el.shelfCount.textContent =
      filtered.length === state.books.length
        ? `${state.books.length} ${state.books.length === 1 ? "book" : "books"}`
        : `${filtered.length} of ${state.books.length}`;

    if (state.books.length === 0) {
      showStatus(el.shelvesStatus, "This shelf has no books yet.");
      return;
    }

    if (filtered.length === 0) {
      showStatus(el.shelvesStatus, "No books match your current filter.");
      return;
    }

    hideStatus(el.shelvesStatus);

    for (const book of filtered) {
      const card = document.createElement("article");
      card.className = "book-card";

      card.appendChild(createCover(book.cover_url, book.title));

      const body = document.createElement("div");
      body.className = "book-body";

      const title = document.createElement("h2");
      title.className = "book-title";
      title.appendChild(
        createLinkOrText(book.title || "Untitled", book.book_url),
      );
      body.appendChild(title);

      if (book.author) {
        const author = document.createElement("div");
        author.className = "book-author";
        author.appendChild(createLinkOrText(book.author, book.author_url));
        body.appendChild(author);
      }

      if (book.rating) {
        body.appendChild(createStars(book.rating));
      }

      if (Array.isArray(book.tags) && book.tags.length > 0) {
        const tagsWrap = document.createElement("div");
        tagsWrap.className = "book-tags";
        for (const tag of book.tags) {
          const span = document.createElement("span");
          span.className = "book-tag";
          span.textContent = tag;
          tagsWrap.appendChild(span);
        }
        body.appendChild(tagsWrap);
      }

      if (book.review) {
        const review = document.createElement("p");
        const isLong = book.review.length > 170;
        review.className = isLong ? "book-review clamped" : "book-review";
        review.textContent = book.review;
        body.appendChild(review);

        if (isLong) {
          const toggle = document.createElement("button");
          toggle.type = "button";
          toggle.className = "link-btn";
          toggle.textContent = "Read more";
          toggle.addEventListener("click", () => {
            const collapsed = review.classList.toggle("clamped");
            toggle.textContent = collapsed ? "Read more" : "Show less";
          });
          body.appendChild(toggle);
        }
      }

      card.appendChild(body);
      el.booksGrid.appendChild(card);
    }
  }

  function renderTimelineFilters() {
    el.timelineFilters.innerHTML = "";
    for (const filter of TIMELINE_FILTERS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        state.timelineFilter === filter.id ? "pill-btn active" : "pill-btn";
      btn.textContent = filter.label;
      btn.addEventListener("click", () => {
        state.timelineFilter = filter.id;
        renderTimelineFilters();
        renderTimeline();
      });
      el.timelineFilters.appendChild(btn);
    }
  }

  async function loadTimeline() {
    if (!state.config.has_timeline) {
      el.timelineList.innerHTML = "";
      el.timelineCount.hidden = true;
      showStatus(
        el.timelineStatus,
        "UPDATES is not configured in .env yet, so the timeline is disabled.",
      );
      return;
    }

    hideStatus(el.timelineStatus);
    el.timelineCount.hidden = true;
    renderSkeletons(el.timelineList, 4);

    try {
      const data = await fetchJson("/timeline");
      state.timeline = Array.isArray(data.timeline) ? data.timeline : [];
      state.timelineLoaded = true;
      renderTimelineFilters();
      renderTimeline();
    } catch (err) {
      el.timelineList.innerHTML = "";
      showStatus(
        el.timelineStatus,
        `Could not load timeline from Goodreads. (${err.message})`,
        { isError: true, onRetry: () => loadTimeline() },
      );
    }
  }

  function renderTimeline() {
    const filtered = state.timeline.filter((entry) =>
      state.timelineFilter === "all"
        ? true
        : entry.action === state.timelineFilter,
    );

    el.timelineList.innerHTML = "";
    el.timelineCount.hidden = false;
    el.timelineCount.textContent =
      filtered.length === state.timeline.length
        ? `${state.timeline.length} ${state.timeline.length === 1 ? "update" : "updates"}`
        : `${filtered.length} of ${state.timeline.length}`;

    if (state.timeline.length === 0) {
      showStatus(el.timelineStatus, "No recent activity found.");
      return;
    }

    if (filtered.length === 0) {
      showStatus(el.timelineStatus, "No updates match this activity filter.");
      return;
    }

    hideStatus(el.timelineStatus);

    for (const entry of filtered) {
      const item = document.createElement("li");
      item.className = "timeline-item";

      if (entry.cover_url) {
        item.appendChild(
          createCover(entry.cover_url, entry.book_title, "timeline-cover"),
        );
      }

      const body = document.createElement("div");
      body.className = "timeline-body";

      const meta = document.createElement("div");
      meta.className = "timeline-meta";
      if (entry.action) {
        const badge = document.createElement("span");
        badge.className = "action-badge";
        badge.textContent = entry.action;
        meta.appendChild(badge);
      }
      if (entry.date) {
        const date = document.createElement("span");
        date.className = "timeline-date";
        date.textContent = entry.date;
        meta.appendChild(date);
      }
      body.appendChild(meta);

      if (entry.book_title) {
        const title = document.createElement("h3");
        title.className = "timeline-title";
        title.appendChild(createLinkOrText(entry.book_title, entry.book_url));
        body.appendChild(title);
      }

      if (entry.author) {
        const author = document.createElement("div");
        author.className = "book-author";
        author.appendChild(createLinkOrText(entry.author, entry.author_url));
        body.appendChild(author);
      }

      if (entry.rating) {
        body.appendChild(createStars(entry.rating));
      }

      if (entry.quote) {
        const bq = document.createElement("blockquote");
        bq.className = "timeline-quote";
        bq.textContent = `“${entry.quote}”`;
        body.appendChild(bq);

        if (safeUrl(entry.quote_url)) {
          const link = createLinkOrText("View quote", entry.quote_url);
          link.style.fontSize = "0.82rem";
          body.appendChild(link);
        }
      }

      item.appendChild(body);
      el.timelineList.appendChild(item);
    }
  }

  async function init() {
    initTheme();
    renderTimelineFilters();

    el.tabShelves.addEventListener("click", () => setView("shelves"));
    el.tabTimeline.addEventListener("click", () => setView("timeline"));
    el.quoteRefresh.addEventListener("click", () => loadQuote());
    el.refreshBtn.addEventListener("click", () => {
      if (state.activeView === "shelves" && state.activeShelf) {
        loadShelf(state.activeShelf);
      } else if (state.activeView === "timeline") {
        loadTimeline();
      }
      if (state.config.has_quotes) {
        loadQuote();
      }
    });

    el.customShelfForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const value = el.customShelfInput.value.trim();
      if (!value) return;
      el.customShelfInput.value = "";
      loadShelf(value);
    });

    el.bookSearch.addEventListener("input", () => {
      state.searchQuery = el.bookSearch.value;
      renderBooks();
    });

    el.bookSort.addEventListener("change", () => {
      state.sortBy = el.bookSort.value;
      renderBooks();
    });

    try {
      state.config = await fetchJson("/api/config");
    } catch {
      showStatus(
        el.shelvesStatus,
        "Could not load API configuration from /api/config.",
        { isError: true, onRetry: () => init() },
      );
      return;
    }

    if (state.config.has_quotes) {
      loadQuote();
    }

    renderShelfPills();
    if (state.config.shelves.length > 0) {
      loadShelf(state.config.shelves[0]);
    } else {
      showStatus(
        el.shelvesStatus,
        "No SHELF_* variables found in .env yet. Enter a shelf name above once configured.",
      );
    }
  }

  init();
})();
