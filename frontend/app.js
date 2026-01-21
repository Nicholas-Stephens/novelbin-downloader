console.log("App.js loaded - version 2");
const { createApp } = Vue;

const app = createApp({
  data() {
    return {
      activeTab: "library", // library, search, trending
      books: [],
      library: {}, // Organized by series
      searchQuery: "",
      searchResults: [],
      isLoading: false,
      sortBy: "updated", // updated, newest, chapters, popular
      filterStatus: null,
      apiBase: "/api",
    };
  },

  computed: {
    filteredBooks() {
      return this.books;
    },
  },

  methods: {
    async loadBooks() {
      try {
        console.log("loadBooks called");
        this.isLoading = true;
        console.log("isLoading set to true");
        
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 5000);
        
        const response = await fetch(
          `${this.apiBase}/books/library/existing`,
          { signal: controller.signal }
        );
        
        clearTimeout(timeout);
        console.log("Response received:", response.status);
        
        const data = await response.json();
        console.log("Library response:", data);
        this.books = data.library || [];
        console.log("Books loaded:", this.books.length, "books");
      } catch (error) {
        console.error("Error loading books:", error);
        this.books = [];
      } finally {
        console.log("loadBooks finally, setting isLoading to false");
        this.isLoading = false;
        console.log("isLoading is now:", this.isLoading);
      }
    },

    async searchBooks() {
      if (!this.searchQuery.trim()) {
        alert("Please enter a search query");
        return;
      }

      try {
        this.isLoading = true;
        const response = await fetch(
          `${this.apiBase}/books/search?q=${encodeURIComponent(this.searchQuery)}`
        );
        const data = await response.json();
        console.log("Search response:", data);
        this.searchResults = data.results || [];
      } catch (error) {
        console.error("Error searching:", error);
        this.searchResults = [];
      } finally {
        this.isLoading = false;
      }
    },

    async getTrendingBooks() {
      try {
        this.isLoading = true;
        const response = await fetch(`${this.apiBase}/books/popular?page=1`);
        const data = await response.json();
        console.log("Trending response:", data);
        this.searchResults = data.results || [];
        this.activeTab = "trending";
      } catch (error) {
        console.error("Error loading trending:", error);
        this.searchResults = [];
      } finally {
        this.isLoading = false;
      }
    },

    async requestBook(bookData) {
      try {
        this.isLoading = true;
        const response = await fetch(`${this.apiBase}/books/request/${bookData.id}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            book_url: bookData.url,
          }),
        });

        const data = await response.json();
        if (response.ok) {
          alert(`Book "${bookData.title}" added to download queue!`);
          this.loadBooks();
          this.searchResults = [];
          this.searchQuery = "";
        } else {
          const errorMsg = typeof data.detail === 'string' 
            ? data.detail 
            : (data.detail ? JSON.stringify(data.detail) : 'Unknown error');
          alert(`Error: ${errorMsg}`);
        }
      } catch (error) {
        console.error("Error requesting book:", error);
        alert("Failed to request book");
      } finally {
        this.isLoading = false;
      }
    },

    async deleteBook(bookId) {
      if (!confirm("Are you sure you want to delete this book?")) {
        return;
      }

      try {
        this.isLoading = true;
        const response = await fetch(`${this.apiBase}/books/${bookId}`, {
          method: "DELETE",
        });

        if (response.ok) {
          alert("Book deleted successfully");
          this.loadBooks();
        }
      } catch (error) {
        console.error("Error deleting book:", error);
        alert("Failed to delete book");
      } finally {
        this.isLoading = false;
      }
    },

    getProgressPercentage(book) {
      if (book.total_chapters === 0) return 0;
      return Math.round((book.downloaded_chapters / book.total_chapters) * 100);
    },

    getStatusColor(status) {
      const colors = {
        downloading: "#ff9800",
        completed: "#4caf50",
        pending: "#2196f3",
        error: "#f44336",
      };
      return colors[status] || "#999";
    },

    switchTab(tab) {
      this.activeTab = tab;
      if (tab === "library") {
        this.loadBooks();
      }
    },

    changeSortBy(sort) {
      this.sortBy = sort;
      this.loadBooks();
    },
  },

  template: `
    <div class="app">
      <header class="header">
        <div class="header-content">
          <h1>📚 NovelBin Downloader</h1>
          <p>Your personal web novel library manager</p>
        </div>
      </header>

      <nav class="navigation">
        <button 
          :class="['nav-btn', { active: activeTab === 'library' }]"
          @click="switchTab('library')"
        >
          📖 My Library
        </button>
        <button 
          :class="['nav-btn', { active: activeTab === 'search' }]"
          @click="switchTab('search')"
        >
          🔍 Search
        </button>
        <button 
          class="nav-btn"
          @click="getTrendingBooks"
        >
          🔥 Trending
        </button>
      </nav>

      <main class="container">
        <!-- Library Tab -->
        <section v-if="activeTab === 'library'" class="tab-content">
          <div v-if="books.length === 0" class="empty-state">
            <p>📭 Your library is empty. Search for books to add them!</p>
          </div>

          <div v-else class="books-grid">
            <div v-for="book in books" :key="book.id" class="book-card">
              <div class="book-info-simple">
                <h3>{{ book.title }}</h3>
                <p class="chapter-count">({{ book.downloaded_chapters }}) chapters</p>
                <button 
                  class="delete-btn-simple"
                  @click="deleteBook(book.id)"
                  title="Delete book"
                >
                  🗑️
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- Search Tab -->
        <section v-if="activeTab === 'search'" class="tab-content">
          <div class="search-container">
            <h2>Search for Books</h2>
            <div class="search-box">
              <input 
                v-model="searchQuery"
                type="text"
                placeholder="Enter book title, author, or genre..."
                @keyup.enter="searchBooks"
              >
              <button 
                @click="searchBooks"
                :disabled="isLoading"
              >
                {{ isLoading ? '⏳ Searching...' : '🔍 Search' }}
              </button>
            </div>

            <div v-if="searchResults.length === 0 && searchQuery" class="empty-state">
              <p>No results found. Try searching by:</p>
              <ul style="margin-top: 1rem; text-align: left; display: inline-block;">
                <li>Novel name (e.g., "adorable food goddess")</li>
                <li>Numeric ID (e.g., "6990206")</li>
                <li>Full URL (e.g., "https://www.fanmtl.com/novel/6990206.html")</li>
              </ul>
            </div>

            <div v-else-if="searchResults.length > 0" class="books-grid">
              <div v-for="book in searchResults" :key="book.id" class="book-card">
                <div class="book-info">
                  <h3>{{ book.title }}</h3>
                  <p v-if="book.error" style="color: #ff6b6b; font-size: 0.9rem; margin-top: 0.5rem;">{{ book.error }}</p>
                  <button 
                    v-if="book.url"
                    class="request-btn"
                    @click="requestBook(book)"
                    :disabled="isLoading"
                  >
                    {{ isLoading ? '⏳ Adding...' : '➕ Add to Library' }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Trending Tab -->
        <section v-if="activeTab === 'trending'" class="tab-content">
          <h2>🔥 Trending Books</h2>
          <div v-if="searchResults.length === 0" class="empty-state">
            <p>Loading trending books...</p>
          </div>
          <div v-else class="books-grid">
            <div v-for="book in searchResults" :key="book.id" class="book-card">
              <div class="book-info">
                <h3>{{ book.title }}</h3>
                <button 
                  class="request-btn"
                  @click="requestBook(book)"
                  :disabled="isLoading"
                >
                  {{ isLoading ? '⏳ Adding...' : '➕ Add to Library' }}
                </button>
              </div>
            </div>
          </div>
        </section>
      </main>

      <div v-if="isLoading" class="loading-overlay">
        <div class="spinner"></div>
      </div>
    </div>
  `,

  mounted() {
    console.log("App mounted, loading books...");
    console.log("Data at mount:", this.$data);
    try {
      this.loadBooks();
    } catch (e) {
      console.error("Mount error:", e);
      this.isLoading = false;
    }
  },
});

app.mount("#app");
