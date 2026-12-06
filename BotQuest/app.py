import os
import logging
from flask import Flask, jsonify, request, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/process', methods=['POST'])
def process_text():
    """Process text using Together AI based on the selected mode"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        text = data.get('text', '').strip()
        mode = data.get('mode', '')
        
        # Validate input
        if not text:
            return jsonify({'error': 'Text input is required'}), 400
        
        if len(text) > 10000:
            return jsonify({'error': 'Text exceeds maximum length of 10,000 characters'}), 400
        
        if not mode:
            return jsonify({'error': 'Processing mode is required'}), 400
        
        # Define prompts for different modes
        prompts = {
            'summarize': f"Please provide a concise summary of the following text:\n\n{text}",
            'expand': f"Please expand and elaborate on the following text with more details and examples:\n\n{text}",
            'rewrite': f"Please rewrite the following text to improve clarity and flow while maintaining the original meaning:\n\n{text}",
            'fix_grammar': f"Please fix any grammar, spelling, and punctuation errors in the following text:\n\n{text}",
            'explain': f"Please explain the following text in simple terms:\n\n{text}",
            'generate_title': f"Please generate a compelling title for the following text:\n\n{text}",
            'ask_anything': f"Please answer the following question or respond to this text:\n\n{text}"
        }
        
        if mode not in prompts:
            return jsonify({'error': 'Invalid processing mode'}), 400
        
        # Call Together AI API
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': MODEL_NAME,
            'messages': [
                {
                    'role': 'user',
                    'content': prompts[mode]
                }
            ],
            'max_tokens': 2000,
            'temperature': 0.7,
            'top_p': 0.9,
            'stream': False
        }
        
        app.logger.debug(f"Sending request to Together AI with mode: {mode}")
        
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': f'AI service error: {response.status_code}. Please try again later.'
            }), 500
        
        result = response.json()
        
        if 'choices' not in result or not result['choices']:
            app.logger.error(f"Unexpected API response: {result}")
            return jsonify({'error': 'Unexpected response from AI service'}), 500
        
        generated_text = result['choices'][0]['message']['content'].strip()
        
        # Prepare response
        response_data = {
            'original_text': text,
            'generated_text': generated_text,
            'mode': mode,
            'original_length': len(text),
            'generated_length': len(generated_text),
            'mode_display': {
                'summarize': 'Summarize',
                'expand': 'Expand',
                'rewrite': 'Rewrite',
                'fix_grammar': 'Fix Grammar',
                'explain': 'Explain',
                'generate_title': 'Generate Title',
                'ask_anything': 'Ask Anything'
            }.get(mode, mode.title())
        }
        
        return jsonify(response_data)
        
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout to Together AI")
        return jsonify({'error': 'Request timeout. Please try again.'}), 500
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Connection error. Please check your internet connection.'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    app.logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
