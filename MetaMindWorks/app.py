import os
import json
import logging
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "metamind-works-secret-key")

# Enable CORS for all routes
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "meta-llama/Llama-3-8b-chat-hf"

def create_system_prompt(transformation_type):
    """Create system prompt based on transformation type"""
    prompts = {
        "summarize": "You are an expert at creating concise, clear summaries. Take the user's input and create a brief, well-structured summary that captures the key points and main ideas.",
        "expand": "You are a creative thinking assistant. Take the user's idea and expand it with detailed explanations, examples, and deeper insights. Add relevant context and explore different angles.",
        "professional": "You are a professional writing assistant. Rewrite the user's text in a polished, professional tone suitable for business communication. Maintain the original meaning while improving clarity and formality.",
        "poem": "You are a creative poet. Transform the user's input into a beautiful, meaningful poem. Use appropriate rhythm, rhyme (if suitable), and poetic devices to create an engaging piece.",
        "bullets": "You are an organizational expert. Convert the user's text into a clear, well-structured bullet-point list. Break down complex ideas into digestible, actionable points."
    }
    return prompts.get(transformation_type, "You are a helpful AI assistant. Process the user's request thoughtfully and provide a useful response.")

@app.route('/')
def index():
    """Serve the main logo maker interface"""
    return render_template('index.html')

@app.route('/api/transform', methods=['POST'])
def transform_text():
    """Transform text using Together AI API"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '').strip()
        transformation_type = data.get('type', 'expand')
        
        if not prompt:
            return jsonify({"error": "No prompt provided"}), 400
        
        # Create system prompt based on transformation type
        system_prompt = create_system_prompt(transformation_type)
        
        # Prepare the request to Together AI
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        app.logger.debug(f"Sending request to Together AI: {transformation_type}")
        
        # Make request to Together AI
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                transformed_text = result['choices'][0]['message']['content']
                return jsonify({
                    "success": True,
                    "transformed_text": transformed_text,
                    "original_prompt": prompt,
                    "transformation_type": transformation_type
                })
            else:
                return jsonify({"error": "No response from AI model"}), 500
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": f"API error: {response.status_code}"}), 500
            
    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timeout - AI service is taking too long"}), 504
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request exception: {str(e)}")
        return jsonify({"error": "Failed to connect to AI service"}), 503
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "MetaMindWorks API"})

@app.route('/')
def serve_frontend():
    """Serve the frontend HTML file"""
    try:
        with open('index.html', 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        return jsonify({"error": "Frontend not found"}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
