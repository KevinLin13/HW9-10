import os
import sqlite3
import json
import urllib.request
import urllib.error
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Movie Scraper Directory")

# Ensure static files directory exists
STATIC_DIR = "static"
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

# Mount the static files directory to serve frontend assets (CSS, JS, images)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def read_index():
    """Serves the index.html frontend page."""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Welcome to Movie Scraper Directory! Frontend static/index.html is not created yet."}

from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str

def get_ollama_model():
    """Queries local Ollama tags API to find the first downloaded model."""
    url = "http://127.0.0.1:11434/api/tags"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=2.0) as response:
            data = json.loads(response.read().decode("utf-8"))
            models = data.get("models", [])
            if models:
                # Return the name of the first available model
                return models[0]["name"]
    except Exception:
        # Ollama is not running or other error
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
        # Give it a reasonable timeout (25 seconds) for local LLM generation
        with urllib.request.urlopen(req, timeout=25.0) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("response", "").strip()
    except Exception as e:
        print(f"Ollama execution error: {e}")
    return None

@app.get("/api/movies")
async def get_movies():
    """Reads movies from movies.db SQLite database and returns all movies as JSON."""
    db_path = "movies.db"
    if not os.path.exists(db_path):
        return {"error": "movies.db not found. Please run crawler.py first."}
    
    try:
        conn = sqlite3.connect(db_path)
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
        return {"error": f"Failed to query movies.db: {str(e)}"}

@app.get("/api/chat/status")
async def chat_status():
    """Returns the status and name of the active local Ollama model."""
    model = get_ollama_model()
    if model:
        return {"status": "online", "model": model}
    return {"status": "offline", "model": None}

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """Processes chatbot requests and queries the movie dataset locally using SQLite movies.db with Ollama LLM integration."""
    user_msg = request.message.strip()
    if not user_msg:
        return {"reply": "請輸入一些訊息與我聊天！"}
        
    db_path = "movies.db"
    if not os.path.exists(db_path):
        return {"reply": "抱歉，系統找不到電影資料庫（movies.db），請先執行 crawler.py。"}

    try:
        conn = sqlite3.connect(db_path)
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
    except Exception as e:
        return {"reply": f"讀取電影資料庫時發生錯誤：{str(e)}"}

    user_msg_lower = user_msg.lower()

    # 1. First check if Ollama is available
    model = get_ollama_model()
    if model:
        # Search for specific movie details to construct Context
        matched_movie = None
        for movie in movies:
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
            
        # Match category recommendations
        categories_list = ["喜剧", "剧情", "动作", "爱情", "科幻", "犯罪", "动画", "悬疑", "惊悚", "恐怖", "冒险", "战争", "奇幻", "古装", "灾难", "武侠", "历史"]
        matched_category = None
        for cat in categories_list:
            if cat in user_msg:
                matched_category = cat
                break
        if matched_category:
            cat_movies = [m for m in movies if m["類別"] and matched_category in m["類別"]]
            cat_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
            if cat_movies:
                top_movies = cat_movies[:5]
                rec_str = "\n".join([
                    f"- 【{m['中文片名']}】 (評分: {m['評分']}分, 地區: {m['國家/地區']}, 類別: {m['類別']})"
                    for m in top_movies
                ])
                context_str += f"\n以下是資料庫中評分最高的前 {len(top_movies)} 部【{matched_category}】電影列表：\n{rec_str}\n"

        # Match general recommendations
        rec_keywords = ["推薦", "推薦一些", "好看", "熱門", "高分", "推薦幾部", "推荐", "recommend", "best", "good"]
        if any(kw in user_msg for kw in rec_keywords):
            sorted_movies = sorted(movies, key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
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
            return {"reply": f"🤖 [Ollama: {model}]\n\n{ollama_reply}"}

    # 2. Rules-based Fallback (Ollama Offline or Failed)
    # Search for specific movie titles mentioned in the message
    matched_movie = None
    for movie in movies:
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
            return {"reply": f"🎬 [本地資料庫]\n\n{reply}"}

        rating_keywords = ["評分", "幾分", "分數", "評價", "好不好看", "推荐吗", "rating", "score"]
        if any(kw in user_msg for kw in rating_keywords):
            reply = f"⭐ **【{title}】的評分資訊：**\n\n這部電影在 Scrape Center 的評分是 **{score}** 分，類型屬於：`{categories}`。"
            return {"reply": f"🎬 [本地資料庫]\n\n{reply}"}

        duration_keywords = ["片長", "多久", "長度", "幾分鐘", "幾分", "duration", "length", "long"]
        if any(kw in user_msg for kw in duration_keywords) and not any(kw in user_msg for kw in ["評分", "幾分評分"]):
            reply = f"⏱️ **【{title}】的片長資訊：**\n\n這部電影的片長為 **{duration}**。"
            return {"reply": f"🎬 [本地資料庫]\n\n{reply}"}

        release_keywords = ["上映", "播出", "年份", "日期", "什麼時候", "何时", "release", "year", "date"]
        if any(kw in user_msg for kw in release_keywords):
            reply = f"📅 **【{title}】的上映資訊：**\n\n上映於 **{release}**（生產國家/地區：`{region}`）。"
            return {"reply": f"🎬 [本地資料庫]\n\n{reply}"}

        reply_msg = (
            f"🎬 **電影基本資訊：【{title}】**\n"
            f"* **原片名**：{original_title if original_title else '無'}\n"
            f"* **評分**：⭐ {score} 分\n"
            f"* **分類**：{categories}\n"
            f"* **地區**：{region}\n"
            f"* **片長**：{duration}\n"
            f"* **上映**：{release}\n\n"
            f"📖 **劇情簡介**：\n{plot if plot else '暫無簡介'}"
        )
        return {"reply": f"🎬 [本地資料庫]\n\n{reply_msg}"}

    # Recommendation based on movie categories
    categories_list = ["喜剧", "剧情", "动作", "爱情", "科幻", "犯罪", "动画", "悬疑", "惊悚", "恐怖", "冒险", "战争", "奇幻", "古装", "灾难", "武侠", "历史"]
    matched_category = None
    for cat in categories_list:
        if cat in user_msg:
            matched_category = cat
            break

    if matched_category:
        cat_movies = [m for m in movies if m["類別"] and matched_category in m["類別"]]
        cat_movies.sort(key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
        if cat_movies:
            top_movies = cat_movies[:5]
            reply_lines = [f"🍿 **為您推薦評分最高的前 {len(top_movies)} 部【{matched_category}】電影：**\n"]
            for i, m in enumerate(top_movies):
                reply_lines.append(f"{i+1}. **{m['中文片名']}** (⭐ {m['評分']}分) - *{m['國家/地區']}*")
            return {"reply": f"🎬 [本地資料庫]\n\n" + "\n".join(reply_lines)}
        else:
            return {"reply": f"🎬 [本地資料庫]\n\n🔍 抱歉，資料庫中目前沒有【{matched_category}】分類的電影。"}

    # High score recommendation
    rec_keywords = ["推薦", "推薦一些", "好看", "熱門", "高分", "推薦幾部", "推荐", "recommend", "best", "good"]
    if any(kw in user_msg for kw in rec_keywords):
        sorted_movies = sorted(movies, key=lambda x: float(x["評分"]) if x["評分"] else 0.0, reverse=True)
        top_movies = sorted_movies[:5]
        reply_lines = ["🏆 **為您推薦評分最高的前 5 部電影：**\n"]
        for i, m in enumerate(top_movies):
            reply_lines.append(f"{i+1}. **{m['中文片名']}** (⭐ {m['評分']}分) - `{m['類別']}`")
        return {"reply": "\n".join(reply_lines)}

    # 4. Fallback response with hints
    fallback_reply = (
        "👋 您好！我是您的電影小助手。我目前收錄了 Scrape Center 100 部精選大片的詳細資料。\n\n"
        "你可以問我類似這些問題：\n"
        "* 💡 **劇情提問**：『霸王别姬在演什麼？』\n"
        "* ⭐ **電影評分**：『這個殺手不太冷幾分？』\n"
        "* ⏱️ **電影片長**：『泰坦尼克号片長多久？』\n"
        "* 🍿 **分類推薦**：『有哪些好看的喜劇電影？』或『推薦一些高分電影』"
    )
    return {"reply": fallback_reply}

if __name__ == "__main__":
    import uvicorn
    # Launch uvicorn server locally on port 8000
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
