document.addEventListener('DOMContentLoaded', () => {
  // Application State
  let movies = [];
  let categories = new Set();
  let activeCategory = 'all';
  let searchTerm = '';
  let minRating = 0.0;
  let sortBy = 'score-desc';

  // DOM Elements
  const moviesGrid = document.getElementById('movies-grid');
  const searchInput = document.getElementById('search-input');
  const clearSearchBtn = document.getElementById('clear-search');
  const sortSelect = document.getElementById('sort-select');
  const ratingSlider = document.getElementById('rating-slider');
  const ratingVal = document.getElementById('rating-val');
  const filteredCount = document.getElementById('filtered-count');
  const categoriesContainer = document.getElementById('categories-container');
  
  // Modal DOM Elements
  const detailsModal = document.getElementById('details-modal');
  const modalClose = document.getElementById('modal-close');
  const modalPoster = document.getElementById('modal-poster');
  const modalTitleCn = document.getElementById('modal-title-cn');
  const modalTitleEn = document.getElementById('modal-title-en');
  const modalScore = document.getElementById('modal-score');
  const modalStars = document.getElementById('modal-stars');
  const modalCategories = document.getElementById('modal-categories');
  const modalRegion = document.getElementById('modal-region');
  const modalDuration = document.getElementById('modal-duration');
  const modalRelease = document.getElementById('modal-release');
  const modalDetailLink = document.getElementById('modal-detail-link');

  // Chatbot DOM Elements
  const chatToggle = document.getElementById('chat-toggle');
  const chatClose = document.getElementById('chat-close');
  const chatWindow = document.getElementById('chat-window');
  const chatMessages = document.getElementById('chat-messages');
  const chatForm = document.getElementById('chat-form');
  const chatInput = document.getElementById('chat-input');
  const chatStatus = document.getElementById('chat-status');

  // Initialize: Fetch movie data from FastAPI backend
  async function init() {
    try {
      const response = await fetch('/api/movies');
      const data = await response.json();
      
      if (data.error) {
        showError(data.error);
        return;
      }
      
      movies = data;
      extractCategories();
      renderCategoryFilters();
      filterAndRender();
      setupEventListeners();
      checkChatStatus();
    } catch (error) {
      showError('無法取得伺服器資料，請確認後端正在運行。');
      console.error(error);
    }
  }

  // Extract unique categories from all movies
  function extractCategories() {
    movies.forEach(movie => {
      if (movie['類別']) {
        const cats = movie['類別'].split(',').map(c => c.trim());
        cats.forEach(c => {
          if (c) categories.add(c);
        });
      }
    });
  }

  // Render category buttons dynamically
  function renderCategoryFilters() {
    const sortedCats = Array.from(categories).sort();
    sortedCats.forEach(cat => {
      const btn = document.createElement('button');
      btn.className = 'cat-btn';
      btn.textContent = cat;
      btn.dataset.category = cat;
      categoriesContainer.appendChild(btn);
    });
  }

  // Show error message on UI
  function showError(msg) {
    moviesGrid.innerHTML = `
      <div class="loader">
        <i class="fa-solid fa-triangle-exclamation" style="font-size: 3rem; color: #ff7675; margin-bottom: 16px;"></i>
        <p style="color: #ff7675; font-weight: bold;">發生錯誤</p>
        <p style="color: var(--text-secondary); font-size: 0.95rem; margin-top: 8px;">${msg}</p>
      </div>
    `;
  }

  // Parse duration string into a number (e.g. "171 分钟" -> 171)
  function parseDuration(durationStr) {
    if (!durationStr) return 0;
    const match = durationStr.match(/\d+/);
    return match ? parseInt(match[0], 10) : 0;
  }

  // Filter and Sort movies, then render to UI
  function filterAndRender() {
    // 1. Filtering
    let filtered = movies.filter(movie => {
      // Search matches Title CN, Title EN, or Region
      const searchStr = `${movie['中文片名']} ${movie['英文/原片名']} ${movie['國家/地區']}`.toLowerCase();
      const matchesSearch = searchStr.includes(searchTerm.toLowerCase());
      
      // Category filter
      let matchesCategory = true;
      if (activeCategory !== 'all') {
        const cats = movie['類別'] ? movie['類別'].split(',').map(c => c.trim()) : [];
        matchesCategory = cats.includes(activeCategory);
      }
      
      // Rating filter
      const rating = parseFloat(movie['評分']) || 0;
      const matchesRating = rating >= minRating;
      
      return matchesSearch && matchesCategory && matchesRating;
    });

    // 2. Sorting
    filtered.sort((a, b) => {
      const scoreA = parseFloat(a['評分']) || 0;
      const scoreB = parseFloat(b['評分']) || 0;
      const durA = parseDuration(a['片長']);
      const durB = parseDuration(b['片長']);

      if (sortBy === 'score-desc') return scoreB - scoreA;
      if (sortBy === 'score-asc') return scoreA - scoreB;
      if (sortBy === 'duration-desc') return durB - durA;
      if (sortBy === 'duration-asc') return durA - durB;
      return 0;
    });

    // Update Stats count
    filteredCount.textContent = filtered.length;

    // 3. Render Cards
    renderGrid(filtered);
  }

  // Render cards grid
  function renderGrid(moviesList) {
    if (moviesList.length === 0) {
      moviesGrid.innerHTML = `
        <div class="loader">
          <i class="fa-solid fa-magnifying-glass" style="font-size: 3rem; color: var(--text-muted); margin-bottom: 16px;"></i>
          <p style="color: var(--text-secondary); font-weight: 500;">找不到符合條件的電影</p>
        </div>
      `;
      return;
    }

    moviesGrid.innerHTML = '';
    moviesList.forEach((movie, index) => {
      const card = document.createElement('div');
      card.className = 'movie-card';
      
      // Delayed fade-in effect
      card.style.opacity = '0';
      card.style.transform = 'translateY(15px)';
      card.style.transition = 'opacity 0.4s ease, transform 0.4s ease, border-color 0.3s, box-shadow 0.3s';
      
      const rating = parseFloat(movie['評分']) || 0.0;
      
      // Extract first 2 categories to show as badges on card
      const cats = movie['類別'] ? movie['類別'].split(',').map(c => c.trim()).slice(0, 2) : [];
      const catBadgesHtml = cats.map(c => `<span class="card-cat-badge">${c}</span>`).join('');

      card.innerHTML = `
        <div class="card-poster">
          <img src="${movie['海報連結'] || '/static/placeholder.jpg'}" alt="${movie['中文片名']} 海報" loading="lazy">
          <div class="card-score">
            <i class="fa-solid fa-star"></i> ${rating.toFixed(1)}
          </div>
        </div>
        <div class="card-content">
          <h3 class="card-title" title="${movie['中文片名']}">${movie['中文片名']}</h3>
          <p class="card-subtitle" title="${movie['英文/原片名']}">${movie['英文/原片名'] || '&nbsp;'}</p>
          <div class="card-categories">
            ${catBadgesHtml}
          </div>
          <div class="card-meta">
            <span class="card-region"><i class="fa-solid fa-earth-asia"></i> ${movie['國家/地區'] || '未知'}</span>
            <span class="card-duration"><i class="fa-solid fa-clock"></i> ${movie['片長'] || '未知'}</span>
          </div>
        </div>
      `;

      // Click event to show modal
      card.addEventListener('click', () => openModal(movie));

      moviesGrid.appendChild(card);
      
      // Trigger animation
      setTimeout(() => {
        card.style.opacity = '1';
        card.style.transform = 'translateY(0)';
      }, index * 20); // staggered entrance
    });
  }

  // Setup UI Event Listeners
  function setupEventListeners() {
    // Search input
    searchInput.addEventListener('input', (e) => {
      searchTerm = e.target.value.trim();
      toggleClearButton();
      filterAndRender();
    });

    // Clear search button
    clearSearchBtn.addEventListener('click', () => {
      searchInput.value = '';
      searchTerm = '';
      toggleClearButton();
      filterAndRender();
      searchInput.focus();
    });

    // Sort select
    sortSelect.addEventListener('change', (e) => {
      sortBy = e.target.value;
      filterAndRender();
    });

    // Rating slider
    ratingSlider.addEventListener('input', (e) => {
      minRating = parseFloat(e.target.value);
      ratingVal.textContent = minRating.toFixed(1);
      filterAndRender();
    });

    // Category pills click
    categoriesContainer.addEventListener('click', (e) => {
      const btn = e.target.closest('.cat-btn');
      if (!btn) return;
      
      // Update active state
      document.querySelectorAll('.cat-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      activeCategory = btn.dataset.category;
      filterAndRender();
    });

    // Close Modal Events
    modalClose.addEventListener('click', closeModal);
    detailsModal.addEventListener('click', (e) => {
      if (e.target === detailsModal) closeModal();
    });
    
    // Close Modal on Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && detailsModal.classList.contains('open')) {
        closeModal();
      }
    });

    // Toggle Chat Window
    chatToggle.addEventListener('click', () => {
      chatWindow.classList.toggle('open');
      if (chatWindow.classList.contains('open')) {
        chatInput.focus();
        checkChatStatus();
        // Clear badge when chat is opened
        const badge = chatToggle.querySelector('.chat-badge');
        if (badge) badge.style.display = 'none';
      }
    });

    chatClose.addEventListener('click', () => {
      chatWindow.classList.remove('open');
    });

    // Chat Form Submit
    chatForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const message = chatInput.value.trim();
      if (!message) return;
      
      // Clear input
      chatInput.value = '';
      
      // Add user message to UI
      appendChatMessage('user', message);
      
      // Show typing indicator
      const typingId = showTypingIndicator();
      
      try {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ message })
        });
        const data = await response.json();
        
        // Remove typing indicator and append bot reply
        removeTypingIndicator(typingId);
        appendChatMessage('bot', data.reply || '抱歉，發生了未知的錯誤。');
      } catch (error) {
        console.error(error);
        removeTypingIndicator(typingId);
        appendChatMessage('bot', '❌ 連線錯誤，請確認後端伺服器是否正常運作。');
      }
    });
  }

  function toggleClearButton() {
    if (searchTerm) {
      clearSearchBtn.classList.add('visible');
    } else {
      clearSearchBtn.classList.remove('visible');
    }
  }

  // Modal Functionality
  function openModal(movie) {
    const score = parseFloat(movie['評分']) || 0.0;
    
    modalPoster.src = movie['海報連結'] || '/static/placeholder.jpg';
    modalTitleCn.textContent = movie['中文片名'];
    modalTitleEn.textContent = movie['英文/原片名'] || '';
    modalScore.textContent = score.toFixed(1);
    
    // Generate star rendering
    modalStars.innerHTML = '';
    const starCount = Math.round(score / 2); // Map 0-10 score to 0-5 stars
    for (let i = 1; i <= 5; i++) {
      const star = document.createElement('i');
      if (i <= starCount) {
        star.className = 'fa-solid fa-star';
      } else {
        star.className = 'fa-regular fa-star';
      }
      modalStars.appendChild(star);
    }
    
    modalCategories.textContent = movie['類別'] || '無';
    modalRegion.textContent = movie['國家/地區'] || '未知';
    modalDuration.textContent = movie['片長'] || '未知';
    modalRelease.textContent = movie['上映日期/資訊'] || '未知';
    modalDetailLink.href = movie['詳情連結'] || '#';
    
    // Disable or enable detail link
    if (!movie['詳情連結']) {
      modalDetailLink.style.display = 'none';
    } else {
      modalDetailLink.style.display = 'inline-flex';
    }

    detailsModal.classList.add('open');
    document.body.style.overflow = 'hidden'; // Lock main scroll
  }

  function closeModal() {
    detailsModal.classList.remove('open');
    document.body.style.overflow = ''; // Unlock main scroll
  }

  // Fetch Ollama/AI status and update header dynamically
  async function checkChatStatus() {
    if (!chatStatus) return;
    try {
      const response = await fetch('/api/chat/status');
      const data = await response.json();
      if (data.status === 'online') {
        chatStatus.innerHTML = `<span class="status-dot" id="chat-status-dot" style="background-color: #2ecc71; box-shadow: 0 0 8px #2ecc71;"></span> 在線 (Ollama: ${data.model})`;
      } else {
        chatStatus.innerHTML = `<span class="status-dot" id="chat-status-dot" style="background-color: #f1c40f; box-shadow: 0 0 8px #f1c40f;"></span> 在線 (本地資料庫)`;
      }
    } catch (error) {
      console.error(error);
      chatStatus.innerHTML = `<span class="status-dot" id="chat-status-dot" style="background-color: #e74c3c; box-shadow: 0 0 8px #e74c3c;"></span> 離線 (伺服器錯誤)`;
    }
  }

  // Chatbot Helper Functions
  function appendChatMessage(sender, text) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-msg ${sender}`;
    
    const bubble = document.createElement('div');
    bubble.className = 'msg-bubble';
    
    // We want to support markdown-like bold text and list formatting
    bubble.innerHTML = formatChatText(text);
    
    msgDiv.appendChild(bubble);
    chatMessages.appendChild(msgDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function formatChatText(text) {
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
      
    // Replace **bold** with <strong>bold</strong>
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // Replace * bullet points
    if (html.includes('\n* ')) {
      const lines = html.split('\n');
      let inList = false;
      const formattedLines = lines.map(line => {
        if (line.startsWith('* ')) {
          let content = line.substring(2);
          let prefix = '';
          if (!inList) {
            prefix = '<ul style="margin-left: 20px; margin-top: 5px;">';
            inList = true;
          }
          return `${prefix}<li>${content}</li>`;
        } else {
          let suffix = '';
          if (inList) {
            suffix = '</ul>';
            inList = false;
          }
          return suffix + line;
        }
      });
      if (inList) {
        formattedLines[formattedLines.length - 1] += '</ul>';
      }
      html = formattedLines.join('<br>');
    } else {
      // Just replace newlines with <br>
      html = html.replace(/\n/g, '<br>');
    }
    return html;
  }

  function showTypingIndicator() {
    const typingId = 'typing-' + Date.now();
    const msgDiv = document.createElement('div');
    msgDiv.className = 'chat-msg bot';
    msgDiv.id = typingId;
    
    const bubble = document.createElement('div');
    bubble.className = 'msg-bubble';
    bubble.innerHTML = `
      <div class="typing-indicator">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
      </div>
    `;
    
    msgDiv.appendChild(bubble);
    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return typingId;
  }

  function removeTypingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) {
      indicator.remove();
    }
  }

  // Start the App
  init();
});
