import streamlit as st
import sqlite3
import os
import json
import urllib.request
import pandas as pd

# Page Configuration
st.set_page_config(
    page_title="Movie Scrape Center - 精選電影目錄",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Dark Mode, Glassmorphism, Neon cyan-purple gradients)
st.markdown("""
<style>
    /* Main Background & Text Color */
    .stApp {
        background-color: #0b0d11 !important;
        color: #f2f2f3 !important;
    }
    
    /* App Title & Header */
    h1, h2, h3, h4, h5, h6, .css-10trblm {
        color: #ffffff !important;
        font-family: 'Outfit', 'Inter', sans-serif !important;
    }
    
    /* Custom Neon Gradient Title */
    .app-title {
        font-size: 2.8rem;
        font-weight: 800;
        text-align: center;
        margin-bottom: 5px;
        font-family: 'Outfit', sans-serif;
    }
    .app-title span {
        background: linear-gradient(135deg, #a29bfe, #00f2fe);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .app-subtitle {
        text-align: center;
        color: #b2bec3;
        font-size: 1.1rem;
        margin-bottom: 30px;
    }

    /* Glassmorphic Container for Controls */
    div[data-testid="stExpander"], .controls-card {
        background: rgba(20, 24, 33, 0.6) !important;
        backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 16px !important;
        padding: 20px !important;
        margin-bottom: 25px !important;
    }

    /* Movie Card Styling */
    .movie-card {
        background: rgba(25, 30, 41, 0.5);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        overflow: hidden;
        margin-bottom: 15px;
        transition: transform 0.3s, border-color 0.3s;
        height: 480px;
        display: flex;
        flex-direction: column;
    }
    
    .card-poster-container {
        position: relative;
        width: 100%;
        height: 280px;
        background-color: rgba(0, 0, 0, 0.2);
    }
    .card-poster-container img {
        width: 100%;
        height: 100%;
        object-fit: cover;
    }
    .card-score-badge {
        position: absolute;
        top: 10px;
        right: 10px;
        background: rgba(11, 13, 17, 0.85);
        backdrop-filter: blur(4px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        color: #fdcb6e;
        font-weight: 800;
        font-size: 0.85rem;
        padding: 3px 7px;
        border-radius: 5px;
    }
    
    .card-content {
        padding: 14px;
        display: flex;
        flex-direction: column;
        flex-grow: 1;
    }
    .card-title-cn {
        font-size: 1.05rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 4px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .card-title-en {
        font-size: 0.8rem;
        color: #636e72;
        margin-bottom: 10px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .card-tags {
        display: flex;
        gap: 5px;
        margin-bottom: 10px;
        flex-wrap: wrap;
    }
    .card-tag {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        color: #b2bec3;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 0.7rem;
    }
    .card-meta-row {
        margin-top: auto;
        padding-top: 8px;
        border-top: 1px solid rgba(255, 255, 255, 0.05);
        display: flex;
        justify-content: space-between;
        font-size: 0.72rem;
        color: #636e72;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- Database Queries -----------------

DB_PATH = "movies.db"

def get_db_movies():
    """Fetches all movies from local SQLite database."""
    if not os.path.exists(DB_PATH):
        return []
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('''
            SELECT 
                title_cn AS "中文片名", 
                title_en AS "英文/原片名", 
                score AS "評分", 
                categories AS "類別", 
                region AS "國家/地區", 
                duration AS "片長", 
                release_date AS "上映日期/資訊", 
                cover_url AS "海報連結", 
                detail_url AS "詳情連結", 
                plot AS "劇情簡介" 
            FROM movies
        ''')
        movies = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return movies
    except Exception as e:
        st.error(f"無法讀取資料庫: {e}")
        return []

movies_data = get_db_movies()

# Extract all categories for filtering
all_categories = set()
for m in movies_data:
    if m["類別"]:
        for cat in m["類別"].split(","):
            all_categories.add(cat.strip())
category_options = ["全部"] + sorted(list(all_categories))

# ----------------- Ollama LLM Helper Functions -----------------

def get_ollama_model():
    """Queries local Ollama tags API to find the first downloaded model."""
    url = "http://127.0.0.1:11434/api/tags"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=1.0) as response:
            data = json.loads(response.read().decode("utf-8"))
            models = data.get("models", [])
            if models:
                return models[0]["name"]
    except Exception:
        pass
    return None

def call_ollama(model: str, system_prompt: str, user_prompt: str):
    """Calls local Ollama generation API to generate a response."""
    url = "http://127.0.0.1:11434/api/generate"
    full_prompt = f"{system_prompt}\n\n使用者問題：{user_prompt}"
    payload = {
        "model": model,
        "prompt": full_prompt,
        "stream": False
    }
    try:
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=20.0) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("response", "").strip()
    except Exception as e:
        print(f"Ollama execution error: {e}")
    return None

# ----------------- Details Modal (st.dialog) -----------------

@st.dialog("電影詳細資訊", width="large")
def show_movie_details(movie):
    col1, col2 = st.columns([2, 3])
    with col1:
        if movie["海報連結"]:
            st.image(movie["海報連結"], use_container_width=True)
        else:
            st.warning("暫無海報")
    with col2:
        st.subheader(movie["中文片名"])
        st.caption(movie["英文/原片名"])
        
        # Star display
        score = float(movie["評分"]) if movie["評分"] else 0.0
        stars = "⭐" * int(round(score / 2))
        st.markdown(f"**評分：** <span style='color:#fdcb6e; font-size:1.2rem; font-weight:bold;'>{score}</span> ({stars})", unsafe_allow_html=True)
        
        # Details grid
        st.markdown(f"**類別：** `{movie['類別']}`")
        st.markdown(f"**國家/地區：** {movie['國家/地區']}")
        st.markdown(f"**片長：** {movie['片長']}")
        st.markdown(f"**上映資訊：** {movie['上映日期/資訊']}")
        
        st.write("---")
        st.markdown("**劇情簡介：**")
        st.write(movie["劇情簡介"] if movie["劇情簡介"] else "暫無劇情簡介。")
        
        st.write("")
        if movie["詳情連結"]:
            st.link_button("🌐 前往 Scrape Center 詳情頁", movie["詳情連結"], type="primary")

# ----------------- App Layout & Navigation -----------------

# Custom Title Section
st.markdown("<div class='app-title'>🎬 Scrape<span>Center</span></div>", unsafe_allow_html=True)
st.markdown("<div class='app-subtitle'>探索精選大片，與 AI 電影小助手即時交流</div>", unsafe_allow_html=True)

# Tabs
tab1, tab2 = st.tabs(["🍿 精選電影目錄", "🤖 AI 電影小助手"])

with tab1:
    # Sidebar Filters
    with st.sidebar:
        st.subheader("🔍 條件篩選面板")
        
        # Search Box
        search_query = st.text_input("搜尋電影名稱或地區...", "").strip()
        
        # Sort selection
        sort_by = st.selectbox(
            "排序方式",
            options=["評分：由高到低", "評分：由低到高", "片長：由長到短", "片長：由短到長"]
        )
        
        # Minimum rating slider
        min_rating = st.slider("最低評分限制", min_value=0.0, max_value=10.0, value=0.0, step=0.5)
        
        # Category selection
        selected_category = st.selectbox("分類篩選", options=category_options)
        
        # Connection status block
        st.write("---")
        st.subheader("📡 AI 狀態指示燈")
        
        ollama_active_model = get_ollama_model()
        if ollama_active_model:
            st.markdown(
                f'<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#2ecc71; box-shadow:0 0 8px #2ecc71; margin-right:5px;"></span> **在線** (Ollama: `{ollama_active_model}`)',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#f1c40f; box-shadow:0 0 8px #f1c40f; margin-right:5px;"></span> **在線** (本地資料庫模式)',
                unsafe_allow_html=True
            )
            st.caption("提示：在本地啟動 Ollama 服務將自動升級為 AI 智慧問答模式。")
    
    # ----------------- Filtering Logic -----------------
    filtered_movies = []
    for m in movies_data:
        # Search match
        search_match = not search_query or (
            search_query.lower() in m["中文片名"].lower() or 
            search_query.lower() in (m["英文/原片名"] or "").lower() or 
            search_query.lower() in (m["國家/地區"] or "").lower()
        )
        # Category match
        category_match = selected_category == "全部" or (
            m["類別"] and selected_category in m["類別"]
        )
        # Rating match
        rating_val = float(m["評分"]) if m["評分"] else 0.0
        rating_match = rating_val >= min_rating
        
        if search_match and category_match and rating_match:
            filtered_movies.append(m)

    # Parsing duration for sorting
    def get_duration_minutes(duration_str):
        if not duration_str:
            return 0
        try:
            # e.g., "171 分钟" -> 171
            import re
            match = re.search(r'\d+', duration_str)
            return int(match.group()) if match else 0
        except Exception:
            return 0

    # Sorting logic
    if sort_by == "評分：由高到低":
        filtered_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
    elif sort_by == "評分：由低到高":
        filtered_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0)
    elif sort_by == "片長：由長到短":
        filtered_movies.sort(key=lambda x: get_duration_minutes(x["片長"]), reverse=True)
    elif sort_by == "片長：由短到長":
        filtered_movies.sort(key=lambda x: get_duration_minutes(x["片長"]))
        
    st.write(f"🔍 已為您篩選出 **{len(filtered_movies)}** / {len(movies_data)} 部精選電影")
    st.write("")
    
    # ----------------- Render Movies Grid -----------------
    if not filtered_movies:
        st.info("找不到符合篩選條件的電影，請調整搜尋關鍵字或分類。")
    else:
        # Render in 4 columns
        COLS_NUM = 4
        for i in range(0, len(filtered_movies), COLS_NUM):
            chunk = filtered_movies[i:i + COLS_NUM]
            cols = st.columns(COLS_NUM)
            for j, movie in enumerate(chunk):
                with cols[j]:
                    # Process categories to badges
                    badges_html = ""
                    if movie["類別"]:
                        badges = [c.strip() for c in movie["類別"].split(",")[:2]]
                        badges_html = "".join([f'<span class="card-tag">{b}</span>' for b in badges])
                    
                    # Score formatting
                    score = float(movie["評分"]) if movie["評分"] else 0.0
                    
                    # HTML Card Wrapper
                    st.markdown(f"""
                    <div class="movie-card">
                        <div class="card-poster-container">
                            <img src="{movie['海報連結'] or 'https://via.placeholder.com/250x350?text=Poster'}" alt="海報">
                            <div class="card-score-badge">★ {score:.1f}</div>
                        </div>
                        <div class="card-content">
                            <div class="card-title-cn" title="{movie['中文片名']}">{movie['中文片名']}</div>
                            <div class="card-title-en" title="{movie['英文/原片名']}">{movie['英文/原片名'] or '&nbsp;'}</div>
                            <div class="card-tags">{badges_html}</div>
                            <div class="card-meta-row">
                                <span>🌐 {movie['國家/地區'] or '未知'}</span>
                                <span>⏱️ {movie['片長'] or '未知'}</span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Button below the card to show detailed dialog
                    if st.button("詳細資訊 🎬", key=f"btn_{movie['中文片名']}_{i}_{j}", use_container_width=True):
                        show_movie_details(movie)

# ----------------- Tab 2: AI Chatbot -----------------

with tab2:
    st.markdown("### 💬 AI 電影小助手")
    st.caption("您可以詢問我關於電影庫中 100 部精選大片的劇情大綱、評分片長，或是請我為您推薦分類好看的電影。")
    
    # Display state banner for Ollama
    ollama_active_model = get_ollama_model()
    if ollama_active_model:
        st.success(f"🤖 目前已啟動本地 Ollama 服務 (模型: `{ollama_active_model}`)，提供您完整的 AI 對話體驗！")
    else:
        st.warning("⚠️ 目前 Ollama 服務處於離線狀態，已為您切換至「本地資料庫檢索模式」。")
        st.info("💡 貼心小幫手：您可在本地電腦上執行 `python main.py` 來啟動 Ollama。在雲端部署時，若未串接雲端 LLM API，系統將自動以此模式穩定運作！")

    # Chat history state initialization
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "您好！我是您的電影小助手。👋 我收錄了 Scrape Center 100 部精選電影的完整資料，包含劇情簡介、評分、片長等。\n\n"
                           "您可以問我類似下面的問題：\n"
                           "* 💡 **劇情提問**：『霸王别姬在演什麼？』\n"
                           "* ⭐ **電影評分**：『這個殺手不太冷有幾分？』\n"
                           "* 🍿 **分類推薦**：『推薦幾部好看的動作電影』"
            }
        ]

    # Render past chat messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Handle new chat inputs
    if user_prompt := st.chat_input("請輸入您的電影問題..."):
        # Append user message
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.write(user_prompt)
            
        # Processing response
        with st.chat_message("assistant"):
            with st.spinner("AI 正在思考中..."):
                user_msg = user_prompt.strip()
                user_msg_lower = user_msg.lower()
                
                reply_content = ""
                
                # Check model availability again
                model = get_ollama_model()
                if model:
                    # 1. AI RAG context construction
                    matched_movie = None
                    for movie in movies_data:
                        title_cn = movie["中文片名"]
                        title_en = movie["英文/原片名"]
                        cn_match = title_cn and (title_cn in user_msg)
                        en_match = title_en and (title_en.lower() in user_msg_lower)
                        if cn_match or en_match:
                            matched_movie = movie
                            break
                            
                    context_str = ""
                    if matched_movie:
                        context_str += (
                            f"以下是關於電影【{matched_movie['中文片名']}】的真實資料：\n"
                            f"- 中文片名：{matched_movie['中文片名']}\n"
                            f"- 英文/原片名：{matched_movie['英文/原片名'] or '無'}\n"
                            f"- 評分：{matched_movie['評分']} 分\n"
                            f"- 類別：{matched_movie['類別']}\n"
                            f"- 國家/地區：{matched_movie['國家/地區']}\n"
                            f"- 片長：{matched_movie['片長']}\n"
                            f"- 上映日期/資訊：{matched_movie['上映日期/資訊']}\n"
                            f"- 劇情簡介：{matched_movie['劇情簡介'] or '暫無'}\n"
                        )
                        
                    # Category recommendations
                    categories_list = ["喜剧", "剧情", "动作", "爱情", "科幻", "犯罪", "动画", "悬疑", "惊悚", "恐怖", "冒险", "战争", "奇幻", "古装", "灾难", "武侠", "历史"]
                    matched_category = None
                    for cat in categories_list:
                        if cat in user_msg:
                            matched_category = cat
                            break
                    if matched_category:
                        cat_movies = [m for m in movies_data if m["類別"] and matched_category in m["類別"]]
                        cat_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
                        if cat_movies:
                            top_movies = cat_movies[:5]
                            rec_str = "\n".join([
                                f"- 【{m['中文片名']}】 (評分: {m['評分']}分, 地區: {m['國家/地區']}, 類別: {m['類別']})"
                                for m in top_movies
                            ])
                            context_str += f"\n以下是資料庫中評分最高的前 {len(top_movies)} 部【{matched_category}】電影列表：\n{rec_str}\n"

                    # General recommendations
                    rec_keywords = ["推薦", "推薦一些", "好看", "熱門", "高分", "推薦幾部", "推荐", "recommend", "best", "good"]
                    if any(kw in user_msg for kw in rec_keywords):
                        sorted_movies = sorted(movies_data, key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
                        top_movies = sorted_movies[:5]
                        rec_str = "\n".join([
                            f"- 【{m['中文片名']}】 (評分: {m['評分']}分, 類別: {m['類別']})"
                            for m in top_movies
                        ])
                        context_str += f"\n以下是資料庫中評分最高的前 5 部電影列表：\n{rec_str}\n"

                    system_prompt = (
                        "你是一個專業的電影小助手客服。請根據以下提供的電影資料庫上下文，親切且專業地回答使用者的問題。\n"
                        "回答規範：\n"
                        "1. 如果資料庫中有提供該電影的資訊，請優先使用該資訊回答，不要憑空捏造。\n"
                        "2. 如果使用者的問題與資料庫中的電影無關，請親切地告訴使用者你目前只收錄了 Scrape Center 100 部精選大片的資料，並推薦他可以詢問的電影問題。\n"
                        "3. 請使用繁體中文（台灣）回答，回答要親切、活潑且專業，並適當加上表情符號。\n"
                        f"\n[電影資料庫上下文]\n{context_str if context_str else '無特定電影上下文，使用者可能在做一般性對話。'}"
                    )
                    
                    ollama_reply = call_ollama(model, system_prompt, user_msg)
                    if ollama_reply:
                        reply_content = f"🤖 [Ollama: {model}]\n\n{ollama_reply}"
                
                # 2. Rule-based Fallback (Ollama Offline or Failed)
                if not reply_content:
                    matched_movie = None
                    for movie in movies_data:
                        title_cn = movie["中文片名"]
                        title_en = movie["英文/原片名"]
                        cn_match = title_cn and (title_cn in user_msg)
                        en_match = title_en and (title_en.lower() in user_msg_lower)
                        if cn_match or en_match:
                            matched_movie = movie
                            break

                    if matched_movie:
                        title = matched_movie["中文片名"]
                        original_title = matched_movie["英文/原片名"]
                        score = matched_movie["評分"]
                        categories = matched_movie["類別"]
                        region = matched_movie["國家/地區"]
                        duration = matched_movie["片長"]
                        release = matched_movie["上映日期/資訊"]
                        plot = matched_movie["劇情簡介"]

                        plot_keywords = ["演什麼", "內容", "大綱", "簡介", "介紹", "故事", "劇情", "演什么", "剧情", "plot", "summary", "about", "story"]
                        if any(kw in user_msg for kw in plot_keywords):
                            if plot:
                                reply = f"🎬 **【{title}】的劇情簡介：**\n\n{plot}"
                            else:
                                reply = f"🎬 抱歉，目前資料庫中沒有【{title}】的劇情簡介。"
                        elif any(kw in user_msg for kw in ["評分", "幾分", "分數", "評價", "好不好看", "rating", "score"]):
                            reply = f"⭐ **【{title}】的評分資訊：**\n\n這部電影在 Scrape Center 的評分是 **{score}** 分，類型屬於：`{categories}`。"
                        elif any(kw in user_msg for kw in ["片長", "多久", "長度", "幾分鐘", "幾分", "duration", "length"]) and not any(kw in user_msg for kw in ["評分"]):
                            reply = f"⏱️ **【{title}】的片長資訊：**\n\n這部電影的片長為 **{duration}**。"
                        elif any(kw in user_msg for kw in ["上映", "播出", "年份", "日期", "什麼時候", "release", "year", "date"]):
                            reply = f"📅 **【{title}】的上映資訊：**\n\n上映於 **{release}**（生產國家/地區：`{region}`）。"
                        else:
                            reply = (
                                f"🎬 **電影基本資訊：【{title}】**\n"
                                f"* **原片名**：{original_title if original_title else '無'}\n"
                                f"* **評分**：⭐ {score} 分\n"
                                f"* **分類**：{categories}\n"
                                f"* **地區**：{region}\n"
                                f"* **片長**：{duration}\n"
                                f"* **上映**：{release}\n\n"
                                f"📖 **劇情簡介**：\n{plot if plot else '暫無簡介'}"
                            )
                        reply_content = f"🎬 [本地資料庫]\n\n{reply}"
                    else:
                        # Category Recommendations
                        categories_list = ["喜剧", "剧情", "动作", "爱情", "科幻", "犯罪", "动画", "悬疑", "惊悚", "恐怖", "冒险", "战争", "奇幻", "古装", "灾難", "武侠", "历史"]
                        matched_category = None
                        for cat in categories_list:
                            if cat in user_msg:
                                matched_category = cat
                                break
                        
                        if matched_category:
                            cat_movies = [m for m in movies_data if m["類別"] and matched_category in m["類別"]]
                            cat_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
                            if cat_movies:
                                top_movies = cat_movies[:5]
                                reply_lines = [f"🍿 **為您推薦評分最高的前 {len(top_movies)} 部【{matched_category}】電影：**\n"]
                                for i, m in enumerate(top_movies):
                                    reply_lines.append(f"{i+1}. **{m['中文片名']}** (⭐ {m['評分']}分) - *{m['國家/地區']}*")
                                reply_content = f"🎬 [本地資料庫]\n\n" + "\n".join(reply_lines)
                            else:
                                reply_content = f"🎬 [本地資料庫]\n\n🔍 抱歉，資料庫中目前沒有【{matched_category}】分類的電影。"
                        elif any(kw in user_msg for kw in ["推薦", "推薦一些", "好看", "熱門", "高分", "推薦幾部", "recommend", "best", "good"]):
                            sorted_movies = sorted(movies_data, key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
                            top_movies = sorted_movies[:5]
                            reply_lines = ["🏆 **為您推薦評分最高的前 5 部電影：**\n"]
                            for i, m in enumerate(top_movies):
                                reply_lines.append(f"{i+1}. **{m['中文片名']}** (⭐ {m['評分']}分) - `{m['類別']}`")
                            reply_content = f"🎬 [本地資料庫]\n\n" + "\n".join(reply_lines)
                        else:
                            # Fallback hint
                            reply_content = (
                                "👋 您好！我是您的電影小助手。我目前收錄了 Scrape Center 100 部精選大片的詳細資料。\n\n"
                                "您可以問我類似這些問題：\n"
                                "* 💡 **劇情提問**：『霸王别姬在演什麼？』\n"
                                "* ⭐ **電影評分**：『這個殺手不太冷幾分？』\n"
                                "* ⏱️ **電影片長**：『泰坦尼克号片長多久？』\n"
                                "* 🍿 **分類推薦**：『有哪些好看的喜劇電影？』或『推薦一些高分電影』"
                            )
                
                # Print reply to screen and state
                st.write(reply_content)
                st.session_state.messages.append({"role": "assistant", "content": reply_content})
