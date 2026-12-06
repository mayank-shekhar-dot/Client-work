import os
import logging
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS
import requests

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "pub_93a8131563624810bc28fadfec1ffebe")
CORS(app)

# NewsData.io API configuration
NEWSDATA_API_KEY = os.getenv("NEWSDATA_API_KEY", "pub_93a8131563624810bc28fadfec1ffebe")
NEWSDATA_API_URL = "https://newsdata.io/api/1/news"
 
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/news')
def get_news():
    """Fetch Indian news from NewsData.io API"""
    try:
        # Parameters for the NewsData.io API
        params = {
            'apikey': NEWSDATA_API_KEY,
            'country': 'in',
            'language': 'en',
            'size': 20  # Limit to 20 articles for performance
        }
        
        app.logger.debug(f"Fetching news with params: {params}")
        
        # Make request to NewsData.io API
        response = requests.get(NEWSDATA_API_URL, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('status') == 'success':
            # Filter and format the news data
            articles = []
            for article in data.get('results', []):
                # Only include articles with required fields
                if article.get('title') and article.get('description'):
                    formatted_article = {
                        'title': article.get('title', 'No Title'),
                        'description': article.get('description', 'No Description'),
                        'source_id': article.get('source_id', 'Unknown Source'),
                        'pubDate': article.get('pubDate', ''),
                        'link': article.get('link', '#'),
                        'image_url': article.get('image_url'),
                        'category': article.get('category', [])
                    }
                    articles.append(formatted_article)
            
            app.logger.debug(f"Successfully fetched {len(articles)} articles")
            return jsonify({
                'status': 'success',
                'articles': articles,
                'total_results': len(articles)
            })
        else:
            app.logger.error(f"NewsData.io API error: {data}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to fetch news from NewsData.io'
            }), 500
            
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout while fetching news")
        return jsonify({
            'status': 'error',
            'message': 'Request timeout. Please try again later.'
        }), 500
        
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to connect to news service. Please check your internet connection.'
        }), 500
        
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'An unexpected error occurred. Please try again later.'
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
