import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_dev")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Tool configurations with specific models and system prompts
TOOLS_CONFIG = {
    "writerbot": {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "system_prompt": "You are WriterBot, a creative writing assistant. Help users with creative writing, storytelling, poetry, and literary content. Provide engaging, imaginative responses."
    },
    "chatbot": {
        "model": "meta-llama/Llama-2-70b-chat-hf",
        "system_prompt": "You are ChatBot, a friendly conversational AI. Engage in casual, helpful conversations on any topic. Be warm, personable, and engaging."
    },
    "advisorbot": {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "system_prompt": "You are AdvisorBot, a decision-making and strategic advice assistant. Help users analyze situations, weigh options, and make informed decisions. Provide practical, thoughtful guidance."
    },
    "tutorbot": {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "system_prompt": "You are TutorBot, an educational assistant. Explain concepts clearly, break down complex topics, and help users learn. Be patient, thorough, and encouraging in your teaching approach."
    }
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/ask', methods=['POST'])
def ask():
    """Handle AI requests from frontend"""
    try:
        data = request.get_json()
        tool = data.get('tool', '').lower()
        prompt = data.get('prompt', '')
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        if tool not in TOOLS_CONFIG:
            return jsonify({"error": "Invalid tool specified"}), 400
        
        # Get tool configuration
        config = TOOLS_CONFIG[tool]
        
        # Prepare request to Together AI API
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": config["model"],
            "messages": [
                {
                    "role": "system",
                    "content": config["system_prompt"]
                },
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
        
        # Make request to Together AI
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            response_data = response.json()
            ai_response = response_data["choices"][0]["message"]["content"]
            return jsonify({"response": ai_response})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({"error": f"AI service error: {response.status_code}"}), 500
            
    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timed out. Please try again."}), 408
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({"error": "Network error. Please check your connection."}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
