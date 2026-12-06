import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Enable CORS for all routes
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

# AI Model mapping
AI_MODELS = {
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf",
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1"
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/process', methods=['POST'])
def process_text():
    """Process text using Together AI API"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        text = data.get('text', '').strip()
        action = data.get('action', 'rewrite')
        model_type = data.get('model_type', 'text')
        tone = data.get('tone', 'casual')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        # Get the appropriate model
        model = AI_MODELS.get(model_type, AI_MODELS['text'])
        
        # Create prompt based on action and tone
        prompt = create_prompt(text, action, tone)
        
        # Make request to Together AI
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
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        response = requests.post(TOGETHER_BASE_URL, json=payload, headers=headers)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": f"AI service error: {response.status_code}"}), 500
        
        result = response.json()
        
        if 'choices' not in result or not result['choices']:
            return jsonify({"error": "No response from AI service"}), 500
        
        processed_text = result['choices'][0]['message']['content'].strip()
        
        return jsonify({
            "original_text": text,
            "processed_text": processed_text,
            "action": action,
            "tone": tone,
            "model": model
        })
        
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({"error": "Failed to connect to AI service"}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500

def create_prompt(text, action, tone):
    """Create appropriate prompt based on action and tone"""
    tone_descriptions = {
        "casual": "casual and conversational",
        "formal": "formal and professional",
        "storytelling": "narrative and engaging",
        "professional": "business-appropriate and polished"
    }
    
    tone_desc = tone_descriptions.get(tone, "clear and well-written")
    
    prompts = {
        "summarize": f"Summarize the following text in a {tone_desc} style. Keep it concise and capture the main points:\n\n{text}",
        "expand": f"Expand and elaborate on the following text in a {tone_desc} style. Add more detail, examples, and depth:\n\n{text}",
        "rewrite": f"Rewrite the following text in a {tone_desc} style. Improve clarity, flow, and engagement:\n\n{text}",
        "shorten": f"Make the following text more concise while maintaining a {tone_desc} style. Remove unnecessary words and keep the key message:\n\n{text}",
        "title": f"Generate 3 compelling titles for the following text in a {tone_desc} style:\n\n{text}",
        "outline": f"Create a structured outline for the following text in a {tone_desc} style:\n\n{text}",
        "improve": f"Improve the grammar, style, and readability of the following text while maintaining a {tone_desc} tone:\n\n{text}"
    }
    
    return prompts.get(action, prompts["rewrite"])

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "message": "VoiceDraft API is running"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
