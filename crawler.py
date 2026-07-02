import os
import ssl
import urllib.request
import time
import sqlite3
from bs4 import BeautifulSoup
import pandas as pd
import sys

# Configure standard output to use utf-8 to prevent encoding errors on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

pages_dir = "pages"
details_dir = os.path.join(pages_dir, "details")

# Ensure cache directories exist
os.makedirs(details_dir, exist_ok=True)

db_path = "movies.db"
csv_path = "movies.csv"

# Step 1: Download pages 1 to 10
print("--- Step 1: Checking and Downloading List Pages (1 to 10) ---")
context = ssl._create_unverified_context()
for page in range(1, 11):
    html_file = os.path.join(pages_dir, f"page{page}.html")
    url = f"https://ssr1.scrape.center/page/{page}"
    
    if not os.path.exists(html_file):
        print(f"Downloading list page {page}: {url}...")
        try:
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            )
            with urllib.request.urlopen(req, context=context) as response:
                html = response.read()
                with open(html_file, 'wb') as f:
                    f.write(html)
            print(f"Saved list page {page} to {html_file}")
            time.sleep(0.2)
        except Exception as e:
            print(f"Error downloading list page {page}: {e}")
            sys.exit(1)
    else:
        print(f"Using cached list page {page}: {html_file}")

# Step 2: Parse list pages and find detail URLs
print("\n--- Step 2: Parsing Movie Listings and Downloading Detail Pages ---")
movies_list = []

for page in range(1, 11):
    html_file = os.path.join(pages_dir, f"page{page}.html")
    if not os.path.exists(html_file):
        continue
        
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'lxml')
    items = soup.select('.item')

    for item in items:
        # Cover Image URL
        cover_img_el = item.select_one('img.cover')
        cover_url = cover_img_el['src'] if cover_img_el else ""
        
        # Detail URL
        detail_el = item.select_one('a.name')
        detail_url = "https://ssr1.scrape.center" + detail_el['href'] if detail_el else ""
        
        # Titles
        title_el = item.select_one('a.name h2')
        title_text = title_el.text.strip() if title_el else ""
        if " - " in title_text:
            title_cn, title_en = title_text.split(" - ", 1)
        else:
            title_cn, title_en = title_text, ""
            
        # Categories
        categories = [btn.span.text.strip() for btn in item.select('.categories button') if btn.span]
        categories_str = ", ".join(categories)
        
        # Region & Duration
        info_divs = item.select('.info')
        region = ""
        duration = ""
        release_date = ""
        
        if len(info_divs) > 0:
            spans = info_divs[0].select('span')
            if len(spans) >= 1:
                region = spans[0].text.strip()
            if len(spans) >= 3:
                duration = spans[2].text.strip()
                
        if len(info_divs) > 1:
            date_span = info_divs[1].select_one('span')
            if date_span:
                release_date = date_span.text.strip()
                
        # Score
        score_el = item.select_one('.score')
        score_val = float(score_el.text.strip()) if score_el and score_el.text.strip() else 0.0
        
        # Extract movie ID for detail page caching
        movie_id = detail_url.rstrip('/').split('/')[-1]
        detail_file = os.path.join(details_dir, f"detail_{movie_id}.html")
        
        # Download detail page if not cached
        if not os.path.exists(detail_file):
            print(f"Downloading details for movie: {title_cn} ({detail_url})...")
            try:
                req = urllib.request.Request(
                    detail_url, 
                    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
                )
                with urllib.request.urlopen(req, context=context) as response:
                    detail_html = response.read()
                    with open(detail_file, 'wb') as f:
                        f.write(detail_html)
                time.sleep(0.1)
            except Exception as e:
                print(f"Error downloading detail page for {title_cn}: {e}")
                
        # Parse plot description from detail page
        plot = ""
        if os.path.exists(detail_file):
            try:
                with open(detail_file, 'r', encoding='utf-8') as f:
                    detail_content = f.read()
                detail_soup = BeautifulSoup(detail_content, 'lxml')
                drama_el = detail_soup.select_one('.drama p')
                if drama_el:
                    plot = drama_el.text.strip()
            except Exception as e:
                print(f"Error parsing detail file {detail_file}: {e}")

        movies_list.append({
            "中文片名": title_cn,
            "英文/原片名": title_en,
            "評分": score_val,
            "類別": categories_str,
            "國家/地區": region,
            "片長": duration,
            "上映日期/資訊": release_date,
            "海報連結": cover_url,
            "詳情連結": detail_url,
            "劇情簡介": plot
        })

print(f"\nSuccessfully parsed {len(movies_list)} movies.")

# Step 3: Write to SQLite Database
print("\n--- Step 3: Saving data to SQLite Database (movies.db) ---")
try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create movies table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS movies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title_cn TEXT UNIQUE,
        title_en TEXT,
        score REAL,
        categories TEXT,
        region TEXT,
        duration TEXT,
        release_date TEXT,
        cover_url TEXT,
        detail_url TEXT,
        plot TEXT
    )
    """)
    
    # Insert or replace records
    for m in movies_list:
        cursor.execute("""
        INSERT OR REPLACE INTO movies (
            title_cn, title_en, score, categories, region, duration, release_date, cover_url, detail_url, plot
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            m["中文片名"], m["英文/原片名"], m["評分"], m["類別"], 
            m["國家/地區"], m["片長"], m["上映日期/資訊"], m["海報連結"], 
            m["詳情連結"], m["劇情簡介"]
        ))
        
    conn.commit()
    
    # Verify count in database
    cursor.execute("SELECT COUNT(*) FROM movies")
    db_count = cursor.fetchone()[0]
    conn.close()
    print(f"Successfully saved and verified {db_count} movies inside SQLite database '{db_path}'!")
except Exception as e:
    print(f"SQLite error: {e}")
    sys.exit(1)

# Step 4: Save to CSV and Markdown for compatibility
print("\n--- Step 4: Exporting compatibility CSV and Markdown files ---")
df = pd.DataFrame(movies_list)
df.to_csv(csv_path, index=False, encoding='utf-8-sig')
print(f"Saved CSV file: {csv_path}")

df_md = df.copy()
df_md["海報連結"] = df_md["海報連結"].apply(lambda x: f'<img src="{x}" width="70" alt="海報">' if x else "")
df_md["詳情連結"] = df_md["詳情連結"].apply(lambda x: f"[詳情頁]({x})" if x else "")
df_md["劇情簡介"] = df_md["劇情簡介"].apply(lambda x: (x[:40] + "...") if len(x) > 40 else x)

markdown_table = df_md.to_markdown(index=False)
with open('movies.md', 'w', encoding='utf-8') as f:
    f.write(markdown_table)
print("Saved Markdown file: movies.md")

print("\nAll crawling and database integration tasks completed successfully!")
