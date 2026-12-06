import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Model configurations
MODELS = {
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf"
}

# Role personas
PERSONAS = {
    "default": "You are a helpful assistant.",
    "doctor": "You are a professional doctor providing medical advice and information.",
    "coder": "You are an expert software developer and programmer.",
    "interviewer": "You are a professional interviewer conducting a job interview.",
    "teacher": "You are an experienced teacher explaining concepts clearly.",
    "analyst": "You are a data analyst providing insights and analysis."
}

# Prompt tags and categories
PROMPT_TAGS = {
    "email": "Help me write a professional email",
    "seo": "Optimize this content for SEO",
    "translate": "Translate the following text",
    "summarize": "Summarize this content",
    "debug": "Help me debug this code",
    "explain": "Explain this concept",
    "review": "Review and improve this",
    "brainstorm": "Help me brainstorm ideas for"
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat requests to Together API"""
    try:
        data = request.get_json()
        
        # Extract request parameters
        prompt = data.get('prompt', '')
        mode = data.get('mode', 'chat')
        persona = data.get('persona', 'default')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
            
        if not TOGETHER_API_KEY:
            return jsonify({'error': 'Together API key not configured'}), 500
            
        # Select model based on mode
        model = MODELS.get(mode, MODELS['chat'])
        
        # Build system message with persona
        system_message = PERSONAS.get(persona, PERSONAS['default'])
        
        # Prepare request payload
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        # Make request to Together API
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        logging.debug(f"Sending request to Together API: {model}")
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code != 200:
            logging.error(f"Together API error: {response.status_code} - {response.text}")
            return jsonify({'error': f'API request failed: {response.status_code}'}), 500
            
        result = response.json()
        
        # Extract response content
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content']
            return jsonify({
                'success': True,
                'response': content,
                'model': model,
                'mode': mode
            })
        else:
            return jsonify({'error': 'No response from API'}), 500
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error occurred'}), 500
    except json.JSONDecodeError as e:
        logging.error(f"JSON decode error: {str(e)}")
        return jsonify({'error': 'Invalid response format'}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/personas', methods=['GET'])
def get_personas():
    """Get available personas"""
    return jsonify(PERSONAS)

@app.route('/api/tags', methods=['GET'])
def get_tags():
    """Get available prompt tags"""
    return jsonify(PROMPT_TAGS)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
