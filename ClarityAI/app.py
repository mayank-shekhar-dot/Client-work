import os
import logging
import requests
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "clarityai-secret-key")

# Enable CORS for all routes
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/completions"
MODEL_NAME = "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_text():
    """Process text using Together AI API"""
    try:
        # Get request data
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        user_input = data.get('input', '').strip()
        task = data.get('task', 'Clarify')
        style = data.get('style', 'Simple')
        
        # Validate input
        if not user_input:
            return jsonify({"error": "Input text cannot be empty"}), 400
        
        # Construct prompt based on task and style
        prompt = f"Task: {task}\nStyle: {style}\nText: \"{user_input}\"\n\nPlease {task.lower()} the above text in a {style.lower()} style. Provide only the processed text without any additional explanation or formatting."
        
        # Prepare Together AI API request
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL_NAME,
            "prompt": prompt,
            "max_tokens": 1024,
            "temperature": 0.7,
            "top_p": 0.9,
            "stop": ["</s>"]
        }
        
        # Make API request
        logging.debug(f"Making API request to Together AI with prompt: {prompt[:100]}...")
        
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        # Check if request was successful
        if response.status_code != 200:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                "error": f"AI service error: {response.status_code}. Please try again."
            }), 500
        
        # Parse response
        result = response.json()
        
        if 'choices' not in result or not result['choices']:
            logging.error(f"Unexpected API response format: {result}")
            return jsonify({
                "error": "Invalid response from AI service. Please try again."
            }), 500
        
        # Extract the generated text
        generated_text = result['choices'][0]['text'].strip()
        
        # Clean up the response (remove any prompt echoing)
        if generated_text.startswith(prompt):
            generated_text = generated_text[len(prompt):].strip()
        
        logging.debug(f"Generated response: {generated_text[:100]}...")
        
        return jsonify({"result": generated_text})
        
    except requests.exceptions.Timeout:
        logging.error("Request to Together AI API timed out")
        return jsonify({"error": "Request timed out. Please try again."}), 504
    
    except requests.exceptions.ConnectionError:
        logging.error("Connection error when calling Together AI API")
        return jsonify({"error": "Connection error. Please check your internet connection."}), 503
    
    except Exception as e:
        logging.error(f"Unexpected error in process_text: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
