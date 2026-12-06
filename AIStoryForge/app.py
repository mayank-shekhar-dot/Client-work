import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate_story', methods=['POST'])
def generate_story():
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        language = data.get('language', 'English')
        
        if not prompt:
            return jsonify({'error': 'Story prompt is required'}), 400
        
        # Create language-specific prompt
        language_prompt = f"Write a creative and engaging story based on the following idea. Write the story in {language}. Make it detailed and immersive:\n\n{prompt}"
        
        # Together AI API request
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {
                    "role": "user",
                    "content": language_prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        app.logger.debug(f"Sending request to Together AI with prompt: {language_prompt[:100]}...")
        
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            story = result['choices'][0]['message']['content']
            app.logger.debug(f"Successfully generated story of length: {len(story)}")
            return jsonify({'story': story})
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': f'API Error: {response.status_code}'}), 500
            
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout to Together AI API")
        return jsonify({'error': 'Request timeout. Please try again.'}), 504
    except requests.exceptions.ConnectionError:
        app.logger.error("Connection error to Together AI API")
        return jsonify({'error': 'Connection error. Please check your internet connection.'}), 503
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
