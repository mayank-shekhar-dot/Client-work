import os
import logging
import requests
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"


# Mode-specific system prompts
MODE_PROMPTS = {
    "generate": "You are a creative content generator. Generate engaging, original content based on the user's request. Be creative and informative.",
    "rewrite": "You are a skilled content rewriter. Rewrite the given content to improve clarity, engagement, and flow while maintaining the original meaning.",
    "summarize": "You are a professional summarizer. Create a concise, clear summary that captures the key points and main ideas of the given content.",
    "explain": "You are a knowledgeable teacher. Explain the given topic or concept in a clear, easy-to-understand way with examples when helpful.",
    "plan": "You are a strategic planner. Create a detailed, actionable plan or outline for the given topic or goal. Include steps, timeline, and considerations.",
    "fix": "You are a skilled editor and problem-solver. Identify and fix issues in the given content, including grammar, logic, structure, or clarity problems.",
    "expand": "You are a content expander. Take the given content and expand it with additional details, examples, context, and related information."
}

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_content():
    """Generate content using Together AI API."""
    try:
        # Get request data
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '').strip()
        mode = data.get('mode', 'generate').lower()
        
        # Validate input
        if not prompt:
            return jsonify({"error": "Prompt cannot be empty"}), 400
        
        if mode not in MODE_PROMPTS:
            return jsonify({"error": f"Invalid mode: {mode}"}), 400
        
        # Prepare API request
        system_prompt = MODE_PROMPTS[mode]
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stop": None
        }
        
        # Make API request
        app.logger.debug(f"Making request to Together AI API with mode: {mode}")
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers, timeout=30)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": f"API request failed: {response.status_code}"}), 500
        
        response_data = response.json()
        
        # Extract generated content
        if 'choices' in response_data and len(response_data['choices']) > 0:
            generated_content = response_data['choices'][0]['message']['content']
            return jsonify({"content": generated_content})
        else:
            app.logger.error(f"Unexpected API response format: {response_data}")
            return jsonify({"error": "Invalid response format from API"}), 500
            
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout to Together AI API")
        return jsonify({"error": "Request timeout. Please try again."}), 504
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({"error": "Network error. Please check your connection."}), 503
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
