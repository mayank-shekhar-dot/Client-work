import os
import json
import logging
import requests
from datetime import datetime, timedelta
from flask import Flask, render_template_string, jsonify, request
from openai import OpenAI

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "fallback-secret-key")

# API configurations
NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY", "03322be69b9c438088d2be986df39fb8")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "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")

# Initialize OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# News categories for filtering
NEWS_CATEGORIES = [
    'general', 'business', 'entertainment', 'health', 
    'science', 'sports', 'technology'
]

# Cache for storing news data to avoid excessive API calls
news_cache = {}
cache_expiry = {}

def get_news_from_api(category='general', query=None, page_size=20):
    """Fetch news from NewsAPI with caching"""
    cache_key = f"{category}_{query}_{page_size}"
    
    # Check if cached data is still valid (30 minutes)
    if cache_key in news_cache and cache_key in cache_expiry:
        if datetime.now() < cache_expiry[cache_key]:
            logging.info(f"Using cached data for {cache_key}")
            return news_cache[cache_key]
    
    try:
        url = "https://newsapi.org/v2/top-headlines"
        params = {
            'apiKey': NEWSAPI_KEY,
            'category': category,
            'language': 'en',
            'pageSize': page_size,
            'sortBy': 'publishedAt'
        }
        
        if query:
            params['q'] = query
            
        logging.info(f"Fetching news from API with params: {params}")
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('status') == 'ok':
            # Cache the data
            news_cache[cache_key] = data
            cache_expiry[cache_key] = datetime.now() + timedelta(minutes=30)
            logging.info(f"Successfully fetched {len(data.get('articles', []))} articles")
            return data
        else:
            logging.error(f"NewsAPI error: {data.get('message', 'Unknown error')}")
            return {'articles': [], 'totalResults': 0}
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching news: {str(e)}")
        return {'articles': [], 'totalResults': 0}
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return {'articles': [], 'totalResults': 0}

def summarize_with_openai(article_content, title):
    """Generate 60-word summary using OpenAI GPT-4o"""
    try:
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        prompt = f"""
        Please create a concise 60-word summary of this news article. 
        Focus on the key facts and main points.
        
        Title: {title}
        Content: {article_content[:1500]}  # Limit content to avoid token limits
        
        Summary (exactly 60 words):
        """
        
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0.3
        )
        
        summary = response.choices[0].message.content.strip()
        logging.info(f"Generated summary for article: {title[:50]}...")
        return summary
        
    except Exception as e:
        logging.error(f"Error generating summary with OpenAI: {str(e)}")
        # Fallback to truncated description
        fallback = article_content[:300] if article_content else title
        words = fallback.split()[:60]
        return ' '.join(words) + ('...' if len(words) == 60 else '')

def process_articles(articles):
    """Process articles by adding AI-generated summaries"""
    processed_articles = []
    
    for article in articles:
        if not article.get('title') or article.get('title') == '[Removed]':
            continue
            
        # Prepare content for summarization
        content = article.get('description', '') or article.get('content', '') or article.get('title', '')
        
        # Generate AI summary
        if content and len(content.strip()) > 50:
            ai_summary = summarize_with_openai(content, article.get('title', ''))
        else:
            ai_summary = article.get('description', article.get('title', ''))[:200] + '...'
        
        # Format published date
        published_at = article.get('publishedAt', '')
        formatted_date = ''
        if published_at:
            try:
                dt = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                formatted_date = dt.strftime('%B %d, %Y at %I:%M %p')
            except:
                formatted_date = published_at
        
        processed_article = {
            'title': article.get('title', 'No Title'),
            'summary': ai_summary,
            'source': article.get('source', {}).get('name', 'Unknown Source'),
            'url': article.get('url', '#'),
            'urlToImage': article.get('urlToImage', ''),
            'publishedAt': formatted_date,
            'description': article.get('description', '')
        }
        
        processed_articles.append(processed_article)
    
    return processed_articles

from flask import render_template

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/news')
def get_news():
    """API endpoint to fetch and process news"""
    category = request.args.get('category', 'general')
    query = request.args.get('q', None)
    page_size = min(int(request.args.get('pageSize', 20)), 50)  # Limit to 50 articles max
    
    if category not in NEWS_CATEGORIES:
        category = 'general'
    
    logging.info(f"API request: category={category}, query={query}, pageSize={page_size}")
    
    # Fetch news from NewsAPI
    news_data = get_news_from_api(category, query, page_size)
    articles = news_data.get('articles', [])
    
    if not articles:
        return jsonify({
            'success': False,
            'message': 'No articles found or API error occurred',
            'articles': [],
            'totalResults': 0
        })
    
    # Process articles with AI summaries
    processed_articles = process_articles(articles)
    
    return jsonify({
        'success': True,
        'articles': processed_articles,
        'totalResults': len(processed_articles),
        'category': category,
        'query': query
    })

@app.route('/api/categories')
def get_categories():
    """API endpoint to get available news categories"""
    return jsonify({
        'categories': [cat.title() for cat in NEWS_CATEGORIES]
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logging.info("Starting Short News in 60 Words application...")
    logging.info(f"NewsAPI Key configured: {'Yes' if NEWSAPI_KEY else 'No'}")
    logging.info(f"OpenAI API Key configured: {'Yes' if OPENAI_API_KEY else 'No'}")
    app.run(host='0.0.0.0', port=5000, debug=True)
