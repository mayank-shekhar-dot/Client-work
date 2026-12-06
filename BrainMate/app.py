import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "brainmate-secret-key")

# Enable CORS for cross-origin requests
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Model configuration based on task type
MODELS = {
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "brainstorm": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "eli5": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "focus": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "summarize": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "reframe": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
}

# Task-specific system prompts
SYSTEM_PROMPTS = {
    "chat": "You are BrainMate, a helpful and intelligent AI assistant. Provide thoughtful, accurate, and engaging responses to help users with their questions and tasks.",
    "brainstorm": "You are BrainMate's brainstorming expert. Generate creative, innovative, and diverse ideas based on the user's input. Provide at least 5-10 unique suggestions with brief explanations.",
    "eli5": "You are BrainMate's ELI5 (Explain Like I'm 5) specialist. Break down complex topics into simple, easy-to-understand explanations using analogies, examples, and clear language that anyone can grasp.",
    "focus": "You are BrainMate's focus and productivity planner. Create structured, actionable daily plans or study blocks with specific time allocations, priorities, and realistic goals.",
    "summarize": "You are BrainMate's summarization expert. Extract and present the key points, main ideas, and essential information from the provided content in a clear, organized format.",
    "reframe": "You are BrainMate's positive thinking coach. Transform negative thoughts, concerns, or situations into constructive, optimistic perspectives while acknowledging the original feelings and providing actionable suggestions.",
    "code": "You are BrainMate's coding assistant. Provide clean, efficient, and well-commented code solutions with explanations. Follow best practices and include helpful tips for implementation."
}

def get_model_for_task(task):
    """Get the appropriate model for the given task"""
    return MODELS.get(task.lower(), MODELS["chat"])

def get_system_prompt_for_task(task):
    """Get the appropriate system prompt for the given task"""
    return SYSTEM_PROMPTS.get(task.lower(), SYSTEM_PROMPTS["chat"])

def call_together_ai(model, messages, max_tokens=2000):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.7,
            "top_p": 0.9,
            "repetition_penalty": 1.1,
            "stream": False
        }
        
        app.logger.debug(f"Making API call to Together AI with model: {model}")
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error("Together AI API timeout")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Together AI API request error: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Unexpected error calling Together AI: {str(e)}")
        return None

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')
    
@app.route('/generate', methods=['POST'])
def generate():
    """Handle AI generation requests"""
    try:
        # Get request data
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        task = data.get('task', 'chat').lower()
        prompt = data.get('prompt', '').strip()
        
        if not prompt:
            return jsonify({"error": "No prompt provided"}), 400
        
        # Get appropriate model and system prompt
        model = get_model_for_task(task)
        system_prompt = get_system_prompt_for_task(task)
        
        # Construct messages for the API
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        app.logger.debug(f"Processing {task} task with model {model}")
        
        # Call Together AI API
        result = call_together_ai(model, messages)
        
        if result:
            return jsonify({
                "success": True,
                "result": result,
                "task": task,
                "model": model
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to generate response. Please check your API key and try again."
            }), 500
            
    except Exception as e:
        app.logger.error(f"Error in generate endpoint: {str(e)}")
        return jsonify({
            "success": False,
            "error": "An unexpected error occurred. Please try again."
        }), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
