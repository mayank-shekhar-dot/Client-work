import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_content():
    """Generate AI content using Together AI API"""
    try:
        data = request.get_json()
        user_input = data.get('input', '').strip()
        content_type = data.get('type', 'Blog Post')
        
        if not user_input:
            return jsonify({'error': 'Input is required'}), 400
            
        # Create prompt based on content type
        prompts = {
            'Blog Post': f"Write a comprehensive blog post about: {user_input}. Include an engaging introduction, main content with subheadings, and a conclusion. Make it informative and engaging.",
            'Email': f"Write a professional email about: {user_input}. Include a clear subject line, proper greeting, body content, and appropriate closing.",
            'Essay': f"Write a well-structured essay about: {user_input}. Include an introduction with thesis statement, body paragraphs with supporting evidence, and a conclusion.",
            'SEO Article': f"Write an SEO-optimized article about: {user_input}. Include relevant keywords, meta description, headings, and content that ranks well in search engines.",
            'Summary': f"Create a concise summary of: {user_input}. Highlight the key points and main ideas in a clear, organized format."
        }
        
        prompt = prompts.get(content_type, prompts['Blog Post'])
        
        # Make API call to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': 'mistralai/Mixtral-8x7B-Instruct-v0.1',
            'messages': [
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 2000,
            'temperature': 0.7,
            'top_p': 0.9
        }
        
        app.logger.debug(f"Sending request to Together AI: {payload}")
        
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        app.logger.debug(f"Together AI response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            generated_content = result['choices'][0]['message']['content']
            return jsonify({'content': generated_content})
        else:
            app.logger.error(f"Together AI API error: {response.text}")
            return jsonify({'error': f'API error: {response.status_code}'}), 500
            
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout to Together AI API")
        return jsonify({'error': 'Request timeout. Please try again.'}), 500
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error. Please check your connection.'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
