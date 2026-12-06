import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Model routing based on task type
MODEL_ROUTING = {
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
}

def get_ai_response(prompt, task_type="chat"):
    """Get AI response from Together AI API"""
    try:
        # Select appropriate model based on task type
        model = MODEL_ROUTING.get(task_type, MODEL_ROUTING["chat"])
        
        # Prepare the request payload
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
            "top_p": 0.9
        }
        
        # Make API request
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            app.logger.error(f"API Error: {response.status_code} - {response.text}")
            return f"Error: Failed to get AI response. Status code: {response.status_code}"
            
    except Exception as e:
        app.logger.error(f"Exception in get_ai_response: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate():
    """Handle AI generation requests"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '')
        task_type = data.get('task_type', 'chat')
        feature = data.get('feature', 'chat')
        
        if not prompt:
            return jsonify({"error": "No prompt provided"}), 400
        
        # Enhance prompt based on feature type
        enhanced_prompt = enhance_prompt_by_feature(prompt, feature)
        
        # Get AI response
        response = get_ai_response(enhanced_prompt, task_type)
        
        return jsonify({
            "response": response,
            "task_type": task_type,
            "feature": feature
        })
        
    except Exception as e:
        app.logger.error(f"Error in generate endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500

def enhance_prompt_by_feature(prompt, feature):
    """Enhance prompt based on the selected feature"""
    
    if feature == "notes":
        return f"Help me organize and improve this note. Make it clear, structured, and well-formatted:\n\n{prompt}"
    
    elif feature == "planner":
        return f"Create a detailed daily plan based on this request. Include time slots, priorities, and actionable tasks:\n\n{prompt}"
    
    elif feature == "todo":
        return f"Help me create and prioritize a to-do list based on this input. Format it as a clear, actionable list with priorities:\n\n{prompt}"
    
    elif feature == "rewrite":
        return f"Rewrite and improve this text. Make it more professional, clear, and engaging while maintaining the original meaning:\n\n{prompt}"
    
    elif feature == "summarize":
        return f"Provide a concise, well-structured summary of the following text. Include key points and main ideas:\n\n{prompt}"
    
    else:  # chat or default
        return prompt

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
