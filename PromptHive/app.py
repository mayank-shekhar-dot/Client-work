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
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

# Available models
AVAILABLE_MODELS = [
    {"id": "mistralai/Mixtral-8x7B-Instruct-v0.1", "name": "Mixtral 8x7B"},
    
]

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available models"""
    return jsonify({"models": AVAILABLE_MODELS})

@app.route('/api/generate', methods=['POST'])
def generate_response():
    """Generate AI response using Together AI API"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        model = data.get('model', 'mistralai/Mixtral-8x7B-Instruct-v0.1')
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        if not TOGETHER_API_KEY:
            return jsonify({"error": "Together AI API key not configured. Please set TOGETHER_API_KEY environment variable."}), 500
        
        # Prepare the request to Together AI
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        # Make request to Together AI
        response = requests.post(
            TOGETHER_BASE_URL,
            headers=headers,
            json=payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            
            return jsonify({
                "response": ai_response,
                "model": model,
                "usage": result.get('usage', {})
            })
        else:
            error_msg = f"Together AI API error: {response.status_code}"
            try:
                error_detail = response.json().get('error', {}).get('message', '')
                if error_detail:
                    error_msg += f" - {error_detail}"
            except:
                pass
            
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": error_msg}), 500
            
    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timeout. The AI model took too long to respond."}), 504
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({"error": "Network error occurred while connecting to Together AI."}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
