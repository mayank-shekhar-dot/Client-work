import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "rapid-prompt-secret-key")

# Together API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_BASE = "https://api.together.xyz/v1/chat/completions"

# Model configurations
MODELS = {
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf"
}

# Role modifications
ROLE_PROMPTS = {
    "Expert": "You are an expert in this field. Provide detailed, authoritative responses.",
    "Student": "Explain this in simple terms as if teaching a student.",
    "Marketer": "Respond from a marketing perspective, focusing on benefits and appeal.",
    "Coder": "Provide technical, code-focused responses with examples."
}

# Quick action prompts
QUICK_ACTIONS = {
    "Summarize": "Please summarize the following text concisely:",
    "Fix Grammar": "Please fix the grammar and improve the writing of the following text:",
    "Translate": "Please translate the following text to English:",
    "Write Code": "Please write code for the following requirement:"
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')


@app.route('/generate', methods=['POST'])
def generate_response():
    """Generate AI response using Together API."""
    try:
        data = request.json
        user_input = data.get('prompt', '').strip()
        mode = data.get('mode', 'text').lower()
        role = data.get('role', '')
        action = data.get('action', '')
        
        if not user_input:
            return jsonify({'error': 'Please enter a prompt'}), 400
        
        # Select model based on mode
        model = MODELS.get(mode, MODELS['text'])
        
        # Build the prompt with role and action modifications
        final_prompt = user_input
        
        if action and action in QUICK_ACTIONS:
            final_prompt = f"{QUICK_ACTIONS[action]} {user_input}"
        
        if role and role in ROLE_PROMPTS:
            final_prompt = f"{ROLE_PROMPTS[role]} {final_prompt}"
        
        # Prepare API request
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': model,
            'messages': [
                {
                    'role': 'user',
                    'content': final_prompt
                }
            ],
            'max_tokens': 2048,
            'temperature': 0.7,
            'stream': False
        }
        
        # Make API request
        response = requests.post(TOGETHER_API_BASE, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            return jsonify({
                'response': ai_response,
                'model': model,
                'mode': mode
            })
        else:
            app.logger.error(f"API Error: {response.status_code} - {response.text}")
            return jsonify({'error': 'AI service temporarily unavailable'}), 500
            
    except Exception as e:
        app.logger.error(f"Error generating response: {str(e)}")
        return jsonify({'error': 'An error occurred while processing your request'}), 500

@app.route('/improve', methods=['POST'])
def improve_response():
    """Improve or modify the AI response."""
    try:
        data = request.json
        original_response = data.get('response', '')
        improvement_type = data.get('type', 'improve')
        mode = data.get('mode', 'text').lower()
        
        if not original_response:
            return jsonify({'error': 'No response to improve'}), 400
        
        # Select model based on mode
        model = MODELS.get(mode, MODELS['text'])
        
        # Define improvement prompts
        improvement_prompts = {
            'regenerate': f"Please provide an alternative response to the same query. Original response: {original_response}",
            'improve': f"Please improve and enhance the following response: {original_response}",
            'shorter': f"Please make the following response more concise and shorter: {original_response}"
        }
        
        prompt = improvement_prompts.get(improvement_type, improvement_prompts['improve'])
        
        # Prepare API request
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': model,
            'messages': [
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 2048,
            'temperature': 0.7,
            'stream': False
        }
        
        # Make API request
        response = requests.post(TOGETHER_API_BASE, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            return jsonify({
                'response': ai_response,
                'model': model,
                'mode': mode
            })
        else:
            app.logger.error(f"API Error: {response.status_code} - {response.text}")
            return jsonify({'error': 'AI service temporarily unavailable'}), 500
            
    except Exception as e:
        app.logger.error(f"Error improving response: {str(e)}")
        return jsonify({'error': 'An error occurred while processing your request'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
