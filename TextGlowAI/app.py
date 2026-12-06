import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests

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

@app.route('/enhance', methods=['POST'])
def enhance_text():
    """Enhance text using Together AI API"""
    try:
        data = request.get_json()
        user_text = data.get('text', '').strip()
        style = data.get('style', 'casual')
        
        if not user_text:
            return jsonify({'error': 'Please provide text to enhance'}), 400
        
        # Create style-specific prompts
        style_prompts = {
            'casual': f"Rewrite the following text in a casual, friendly tone while maintaining the original meaning:\n\n{user_text}",
            'formal': f"Rewrite the following text in a formal, professional tone while maintaining the original meaning:\n\n{user_text}",
            'poetic': f"Rewrite the following text in a poetic, artistic style while maintaining the original meaning:\n\n{user_text}",
            'friendly': f"Rewrite the following text in a warm, friendly tone while maintaining the original meaning:\n\n{user_text}",
            'professional_email': f"Rewrite the following text as a professional email while maintaining the original meaning:\n\n{user_text}"
        }
        
        prompt = style_prompts.get(style, style_prompts['casual'])
        
        # Prepare the API request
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
            'max_tokens': 1000,
            'temperature': 0.7
        }
        
        # Make API request to Together AI
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            enhanced_text = result['choices'][0]['message']['content']
            return jsonify({'enhanced_text': enhanced_text})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'Failed to enhance text. Please try again.'}), 500
            
    except Exception as e:
        logging.error(f"Error in enhance_text: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
