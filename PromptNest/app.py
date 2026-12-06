import os
import logging
import requests
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key")

# Enable CORS for all routes
CORS(app)

# Together AI API configuration
TOGETHER_API_URL = "https://api.together.xyz/v1/completions"
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
MODEL_NAME = "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"

@app.route('/process', methods=['POST'])
def process_prompt():
    """
    Process a prompt using Together AI API
    Expects JSON payload with 'input' and 'task' fields
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        input_prompt = data.get('input', '')
        task = data.get('task', 'Test')
        
        if not input_prompt:
            return jsonify({"error": "Input prompt is required"}), 400
        
        # Modify prompt based on task
        if task == "Improve":
            formatted_prompt = f"Improve this prompt:\n{input_prompt}"
        else:
            formatted_prompt = input_prompt
        
        # Prepare API request
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL_NAME,
            "prompt": formatted_prompt,
            "max_tokens": 512,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        # Make API request to Together AI
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": f"API request failed: {response.status_code}"}), 500
        
        response_data = response.json()
        
        # Extract result from API response
        if 'choices' in response_data and len(response_data['choices']) > 0:
            result = response_data['choices'][0].get('text', '')
            return jsonify({"result": result})
        else:
            app.logger.error(f"Unexpected API response format: {response_data}")
            return jsonify({"error": "Unexpected response format from AI API"}), 500
            
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({"error": "Failed to connect to AI API"}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "PromptNest"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
