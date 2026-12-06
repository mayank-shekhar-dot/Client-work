import os
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "chatnest-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_response():
    """Handle chat completion requests to Together AI"""
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({'error': 'No prompt provided'}), 400
        
        user_prompt = data['prompt'].strip()
        
        if not user_prompt:
            return jsonify({'error': 'Empty prompt provided'}), 400
        
        if not TOGETHER_API_KEY:
            return jsonify({'error': 'Together AI API key not configured'}), 500
        
        # Prepare the request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': 'meta-llama/Llama-3-8b-chat-hf',
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are ChatNest AI, a helpful assistant that provides coding help, life advice, and creative solutions. Be friendly, informative, and concise in your responses.'
                },
                {
                    'role': 'user',
                    'content': user_prompt
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.7,
            'top_p': 0.9,
            'stream': False
        }
        
        app.logger.debug(f"Sending request to Together AI: {payload}")
        
        # Make request to Together AI
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        app.logger.debug(f"Together AI response status: {response.status_code}")
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.text}")
            return jsonify({
                'error': f'AI service error: {response.status_code}'
            }), 500
        
        response_data = response.json()
        app.logger.debug(f"Together AI response data: {response_data}")
        
        if 'choices' not in response_data or not response_data['choices']:
            return jsonify({'error': 'No response from AI service'}), 500
        
        ai_response = response_data['choices'][0]['message']['content']
        
        return jsonify({
            'response': ai_response,
            'status': 'success'
        })
        
    except requests.exceptions.Timeout:
        app.logger.error("Request to Together AI timed out")
        return jsonify({'error': 'Request timed out. Please try again.'}), 500
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error. Please check your connection.'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
