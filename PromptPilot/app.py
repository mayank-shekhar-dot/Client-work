import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "promptpilot-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1"

@app.route('/')
def serve_frontend():
    """Serve the main frontend HTML file"""
    return send_from_directory('templates', 'index.html')

@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available Together AI models"""
    try:
        response = requests.get(
            f"{TOGETHER_BASE_URL}/models",
            headers={
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            models = response.json()
            # Filter for chat models
            chat_models = [
                model for model in models.get('data', [])
                if 'chat' in model.get('type', '').lower() or 
                   any(keyword in model.get('id', '').lower() 
                       for keyword in ['chat', 'instruct', 'llama', 'mistral', 'qwen'])
            ]
            return jsonify({"success": True, "models": chat_models})
        else:
            logging.error(f"Failed to fetch models: {response.status_code}")
            return jsonify({"success": False, "error": "Failed to fetch models"}), 500
            
    except Exception as e:
        logging.error(f"Error fetching models: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat_completion():
    """Handle chat completion requests to Together AI"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
            
        prompt = data.get('prompt', '')
        model = data.get('model', 'meta-llama/Llama-2-7b-chat-hf')
        max_tokens = data.get('max_tokens', 1000)
        temperature = data.get('temperature', 0.7)
        
        if not prompt:
            return jsonify({"success": False, "error": "Prompt is required"}), 400
        
        # Prepare the request to Together AI
        together_payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1,
            "stop": ["<|eot_id|>", "<|end_of_text|>"],
            "stream": False
        }
        
        response = requests.post(
            f"{TOGETHER_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            },
            json=together_payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Extract the response and usage info
            message_content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
            usage = result.get('usage', {})
            
            return jsonify({
                "success": True,
                "response": message_content,
                "usage": {
                    "prompt_tokens": usage.get('prompt_tokens', 0),
                    "completion_tokens": usage.get('completion_tokens', 0),
                    "total_tokens": usage.get('total_tokens', 0)
                },
                "model": model
            })
        else:
            logging.error(f"Together AI error: {response.status_code} - {response.text}")
            return jsonify({
                "success": False, 
                "error": f"API Error: {response.status_code}"
            }), 500
            
    except Exception as e:
        logging.error(f"Error in chat completion: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/enhance-prompt', methods=['POST'])
def enhance_prompt():
    """Enhance a prompt using Together AI"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
            
        original_prompt = data.get('prompt', '')
        
        if not original_prompt:
            return jsonify({"success": False, "error": "Prompt is required"}), 400
        
        enhancement_prompt = f"""Please improve and enhance the following prompt to make it more effective for AI models. Make it clearer, more specific, and better structured while maintaining the original intent:

Original prompt: "{original_prompt}"

Enhanced prompt:"""
        
        together_payload = {
            "model": "meta-llama/Llama-2-7b-chat-hf",
            "messages": [
                {
                    "role": "user",
                    "content": enhancement_prompt
                }
            ],
            "max_tokens": 500,
            "temperature": 0.3,
            "top_p": 0.7,
            "stream": False
        }
        
        response = requests.post(
            f"{TOGETHER_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            },
            json=together_payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            enhanced_prompt = result.get('choices', [{}])[0].get('message', {}).get('content', '')
            
            return jsonify({
                "success": True,
                "enhanced_prompt": enhanced_prompt.strip()
            })
        else:
            logging.error(f"Together AI error: {response.status_code} - {response.text}")
            return jsonify({
                "success": False, 
                "error": f"API Error: {response.status_code}"
            }), 500
            
    except Exception as e:
        logging.error(f"Error enhancing prompt: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)