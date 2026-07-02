# Movie Scrape Center & AI Chatbot 🎬

🔗 **Live Demo**: [https://hw9-10-gqxcqmwhp63vbbssyspzut.streamlit.app/](https://hw9-10-gqxcqmwhp63vbbssyspzut.streamlit.app/)

本專案是一個集成了**精選電影爬蟲**、**極致美觀的電影目錄網站**以及 **AI 智慧電影小助手** 的完整全端應用。支援 FastAPI 本地伺服器（搭配自訂網頁 UI）與 Streamlit 雲端快速部署。

---

## ✨ 專案特色

### 1. 🕷️ 電影資料爬蟲 (`crawler.py`)
* 針對 Scrape Center (`https://ssr1.scrape.center`) 進行前 10 頁共 100 部電影的精準抓取。
* 具備本地網頁快取機制（Cache），避免重複請求。
* 自動抓取詳情頁中的劇情簡介，並將資料持久化儲存至 SQLite 資料庫 (`movies.db`)，同時匯出 CSV 與 Markdown 檔案以利相容。

### 2. 🍿 極致視覺電影目錄 (FastAPI & Custom HTML/CSS/JS)
* **現代深色美學 (Glassmorphic UI)**：主打深色調搭配毛玻璃背景特效、霓虹發光氣泡動畫（紫青漸層）。
* **流暢互動設計**：電影卡片具備懸停放大、霓虹光圈陰影，並有交錯延遲的滑入載入動畫。
* **強大篩選功能**：支援即時關鍵字搜尋、最低評分滑桿、排序選擇（評分與片長）、動態類別按鈕。
* **毛玻璃詳情彈窗 (Modal)**：展示大尺寸海報、星星評分條、國家片長與上映日期。

### 3. 🤖 AI 電影小助手 (Local LLM & RAG Integration)
* **智慧 RAG 對話**：會根據使用者輸入自動檢索 SQLite 資料庫內相關的電影資料或高分推薦，作為 AI 上下文。
* **本地大語言模型**：串接本地運行的 Ollama 服務（推薦搭配 `gemma2:2b` 輕量模型），推理速度極快。
* **狀態指示燈**：在聊天視窗頂部動態顯示 AI 連線狀態（🟢 在線 Ollama / 🟡 在線 本地資料庫 / 🔴 伺服器異常）。

### 4. ☁️ Streamlit 雲端版 (`streamlit_app.py`)
* 針對 Streamlit Community Cloud 提供專屬改版。
* 完美保留原版深色視覺風格與 HSL 霓虹卡片特效。
* 使用 `st.dialog` 製作精美詳情視窗，並附帶原生 Streamlit AI 聊天分頁。

---

## 📂 檔案目錄說明

```
.
├── pages/                  # 爬蟲快取的 HTML 列表與詳情頁
├── static/                 # FastAPI 前端靜態網頁資源
│   ├── index.html          # 主頁面 HTML (包含 AI 聊天視窗)
│   ├── style.css           # 極致視覺效果 CSS 樣式
│   └── app.js              # 前端控制邏輯與 AI 對話 API 串接
├── crawler.py              # 電影數據爬蟲腳本
├── main.py                 # FastAPI 後端伺服器 (提供電影數據與 AI API)
├── streamlit_app.py        # Streamlit 雲端部署專屬入口
├── requirements.txt        # Streamlit 雲端部署相依套件
├── movies.db               # SQLite 電影資料庫 (已包含 100 筆精選電影)
├── movies.csv              # 備份 CSV 資料表
├── movies.md               # 備份 Markdown 對照表
└── README.md               # 本說明文件
```

---

## 🛠️ 本地運行指南

### 1. 安裝必要套件
請確保您已安裝 Python 3.10+，並在終端機執行：
```bash
pip install fastapi uvicorn pydantic pandas streamlit beautifulsoup4 lxml jinja2
```

### 2. 運行爬蟲（選用，已附帶資料庫）
若需要重新爬取最新數據，可執行：
```bash
python crawler.py
```

### 3. 啟動 FastAPI 服務與網頁 UI
執行以下指令啟動後端：
```bash
python main.py
```
啟動後，請以瀏覽器打開：👉 [**http://127.0.0.1:8000**](http://127.0.0.1:8000)

### 4. 啟用本地 AI 對話功能
1. 安裝 [Ollama 官方客戶端](https://ollama.com/)。
2. 啟動 Ollama 服務並在終端機拉取模型：
   ```bash
   ollama pull gemma2:2b
   ```
3. 重新整理網頁，聊天小助手燈號將會變為綠色（🟢 在線），即刻享受高速本地 AI 問答！

### 5. 本地執行 Streamlit 介面
如果您想在本地啟動 Streamlit 版本，請執行：
```bash
streamlit run streamlit_app.py
```

---

## ⚙️ 雲端部署

本專案支援一鍵部署至 **Streamlit Community Cloud**：
1. 將此專案推送至您的 GitHub 倉庫。
2. 登入 [Streamlit Share](https://share.streamlit.io/) 並連結您的 GitHub 帳號。
3. 建立新 App，選擇此倉庫，分支設為 `main`，入口點設為 `streamlit_app.py`。
4. 點選 **Deploy** 即完成部署！
