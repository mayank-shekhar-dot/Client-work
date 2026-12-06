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

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Model mappings based on task type
MODEL_MAPPING = {
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1"
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')
@app.route('/generate', methods=['POST'])
def generate():
    """Generate AI content using Together AI API"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '').strip()
        task = data.get('task', 'text')
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        if task not in MODEL_MAPPING:
            return jsonify({"error": "Invalid task type"}), 400
        
        # Get the appropriate model for the task
        model = MODEL_MAPPING[task]
        
        # Prepare the API request
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Customize system message based on task
        system_messages = {
            "code": "You are an expert programmer. Provide clean, well-commented code with explanations.",
            "text": "You are a skilled writer. Create engaging, informative, and well-structured content.",
            "chat": "You are a helpful AI assistant. Provide clear, accurate, and helpful responses."
        }
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_messages[task]},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        app.logger.debug(f"Making API request to Together AI with model: {model}")
        
        # Make the API request
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                "error": f"API request failed with status {response.status_code}",
                "details": response.text
            }), 500
        
        response_data = response.json()
        
        # Extract the generated content
        if 'choices' in response_data and len(response_data['choices']) > 0:
            generated_content = response_data['choices'][0]['message']['content']
            
            return jsonify({
                "success": True,
                "content": generated_content,
                "model": model,
                "task": task
            })
        else:
            app.logger.error(f"Unexpected API response format: {response_data}")
            return jsonify({"error": "Unexpected response format from API"}), 500
            
    except requests.exceptions.Timeout:
        app.logger.error("API request timed out")
        return jsonify({"error": "Request timed out. Please try again."}), 408
    
    except requests.exceptions.RequestException as e:
        app.logger.error(f"API request failed: {str(e)}")
        return jsonify({"error": f"Failed to connect to AI service: {str(e)}"}), 503
    
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "AIBuilderPro"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
