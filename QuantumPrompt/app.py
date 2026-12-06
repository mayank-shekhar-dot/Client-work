import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key-for-dev")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/enhance-prompt', methods=['POST'])
def enhance_prompt():
    """Enhance a user prompt using Together AI's LLM"""
    try:
        # Get the prompt from request
        data = request.get_json()
        if not data or 'prompt' not in data:
            return jsonify({'error': 'Prompt is required'}), 400
        
        original_prompt = data['prompt'].strip()
        if not original_prompt:
            return jsonify({'error': 'Prompt cannot be empty'}), 400
        
        logger.debug(f"Enhancing prompt: {original_prompt}")
        
        # Prepare the enhancement prompt for the AI
        system_prompt = """You are an expert AI prompt engineer. Your task is to enhance and improve user prompts to make them more effective, clear, and likely to produce better results from AI models.

When enhancing a prompt, consider:
1. Clarity and specificity
2. Context and background information
3. Desired output format
4. Tone and style guidelines
5. Examples when helpful
6. Constraints and requirements

Provide an enhanced version that maintains the user's intent while making it more effective."""

        user_message = f"Please enhance this prompt to make it more effective:\n\n{original_prompt}"
        
        # Prepare request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': 'meta-llama/Llama-3-70b-chat-hf',
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_message}
            ],
            'max_tokens': 1000,
            'temperature': 0.7,
            'top_p': 0.9,
            'repetition_penalty': 1.1
        }
        
        # Make request to Together AI
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code != 200:
            logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': f'API request failed: {response.status_code}'
            }), 500
        
        result = response.json()
        
        # Extract enhanced prompt
        if 'choices' not in result or not result['choices']:
            logger.error(f"Unexpected API response format: {result}")
            return jsonify({'error': 'Invalid response from AI service'}), 500
        
        enhanced_prompt = result['choices'][0]['message']['content'].strip()
        
        logger.debug(f"Enhanced prompt generated successfully")
        
        return jsonify({
            'original_prompt': original_prompt,
            'enhanced_prompt': enhanced_prompt,
            'success': True
        })
        
    except requests.exceptions.Timeout:
        logger.error("Request to Together AI timed out")
        return jsonify({'error': 'Request timed out. Please try again.'}), 504
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Failed to connect to AI service'}), 503
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
