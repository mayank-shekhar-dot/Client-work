from flask import Flask, jsonify, request, render_template, send_from_directory
import os
import json
import requests
import hashlib
import sqlite3
import feedparser
from datetime import datetime
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import openai
from typing import List, Dict

app = Flask(__name__, template_folder='templates')  # ⬅ HTML templates folder defined
CORS(app)

# Config
NEWS_API_KEY = os.getenv('NEWS_API_KEY', 'your_newsapi_key_here')
OPENAI_API_KEY = os.getenv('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', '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')
DATABASE_FILE = 'weird_news.db'

# OpenAI Setup
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

WEIRD_CATEGORIES = {
    'ufo': ['UFO', 'alien', 'extraterrestrial', 'area 51'],
    'crime': ['bizarre crime', 'weird criminal'],
    'animals': ['weird animal', 'strange pet'],
    'invention': ['bizarre invention'],
    'weather': ['weird storm'],
    'food': ['weird food'],
    'technology': ['tech fail', 'weird AI']
}

RSS_SOURCES = [
    'https://feeds.feedburner.com/oddlyenough',
    'https://www.reddit.com/r/nottheonion/.rss',
    'https://www.vice.com/en/rss',
    'https://boingboing.net/feed',
]

# --- Database ---
class WeirdNewsDB:
    def __init__(self):
        self.init_db()
    
    def init_db(self):
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stories (
                id TEXT PRIMARY KEY,
                title TEXT, summary TEXT, content TEXT,
                url TEXT, image_url TEXT,
                category TEXT, tags TEXT,
                reactions TEXT, publish_date TEXT,
                is_wtf_of_day INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def save_story(self, story_data: Dict) -> str:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        story_id = hashlib.md5(story_data['url'].encode()).hexdigest()
        cursor.execute('''
            INSERT OR REPLACE INTO stories 
            (id, title, summary, content, url, image_url, category, tags, reactions, publish_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            story_id,
            story_data.get('title', ''),
            story_data.get('summary', ''),
            story_data.get('content', ''),
            story_data.get('url', ''),
            story_data.get('image_url', ''),
            story_data.get('category', ''),
            json.dumps(story_data.get('tags', [])),
            json.dumps(story_data.get('reactions', {'😱': 0, '😂': 0})),
            story_data.get('publish_date', datetime.now().isoformat())
        ))
        conn.commit()
        conn.close()
        return story_id

    def get_stories(self, limit=20, category=None) -> List[Dict]:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        query = "SELECT * FROM stories WHERE 1=1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY publish_date DESC LIMIT ?"
        params.append(limit)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                'id': row[0],
                'title': row[1],
                'summary': row[2],
                'content': row[3],
                'url': row[4],
                'image_url': row[5],
                'category': row[6],
                'tags': json.loads(row[7]),
                'reactions': json.loads(row[8]),
                'publish_date': row[9],
                'is_wtf_of_day': bool(row[10]),
                'created_at': row[11]
            }
            for row in rows
        ]

# --- News Fetcher ---
class NewsProcessor:
    def fetch_rss_stories(self, rss_url: str) -> List[Dict]:
        stories = []
        feed = feedparser.parse(rss_url)
        for entry in feed.entries[:10]:
            stories.append({
                'title': entry.get('title', ''),
                'summary': entry.get('summary', ''),
                'content': entry.get('description', ''),
                'url': entry.get('link', ''),
                'publish_date': entry.get('published', '')
            })
        return stories

    def fetch_news_api_stories(self, query: str) -> List[Dict]:
        if not NEWS_API_KEY:
            return []
        url = "https://newsapi.org/v2/everything"
        params = {
            'q': query,
            'apiKey': NEWS_API_KEY,
            'language': 'en',
            'sortBy': 'publishedAt',
            'pageSize': 5
        }
        try:
            r = requests.get(url, params=params)
            articles = r.json().get('articles', [])
            return articles
        except:
            return []

# --- Init ---
db = WeirdNewsDB()
news = NewsProcessor()

# --- Routes ---
@app.route('/')
def index():
    return render_template('news.html')  # ⬅ Frontend page shown

@app.route('/api/stories')
def all_stories():
    limit = int(request.args.get('limit', 20))
    category = request.args.get('category')
    return jsonify(db.get_stories(limit, category))

@app.route('/api/fetch-news')
def fetch_and_store():
    new_stories = []

    # RSS
    for rss in RSS_SOURCES:
        stories = news.fetch_rss_stories(rss)
        for s in stories:
            s['category'] = 'rss'
            s['tags'] = ['weird']
            s['image_url'] = ''
            db.save_story(s)
            new_stories.append(s)

    # NewsAPI
    for cat, keywords in WEIRD_CATEGORIES.items():
        for kw in keywords[:1]:
            stories = news.fetch_news_api_stories(kw)
            for s in stories:
                story_data = {
                    'title': s.get('title', ''),
                    'summary': s.get('description', ''),
                    'content': s.get('content', ''),
                    'url': s.get('url', ''),
                    'image_url': s.get('urlToImage', ''),
                    'publish_date': s.get('publishedAt', ''),
                    'category': cat,
                    'tags': ['WTF', 'Odd'],
                }
                db.save_story(story_data)
                new_stories.append(story_data)
    return jsonify({'added': len(new_stories)})

    # Example API route returning some dummy news JSON
@app.route('/api/stories')
def stories():
    sample_news = [
        {"title": "Weird Story 1", "summary": "This is a weird story summary."},
        {"title": "Weird Story 2", "summary": "Another weird story."}
    ]
    return jsonify(sample_news)

if __name__ == '__main__':
    print("🌀 Weird News Flask API is running!")
    app.run(debug=True, host='0.0.0.0', port=5000)
