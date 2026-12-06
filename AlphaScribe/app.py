import os
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "alphascribe-secret-key-2025")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def get_ai_prompt(mode, text):
    """Generate appropriate prompt based on the selected mode"""
    prompts = {
        "summarize": f"Please provide a concise and comprehensive summary of the following text. Focus on the main points and key information:\n\n{text}",
        "expand": f"Please expand and elaborate on the following text. Add more detail, examples, and context while maintaining the original meaning and tone:\n\n{text}",
        "rewrite": f"Please rewrite the following text to improve clarity, flow, and readability while preserving the original meaning:\n\n{text}",
        "fix_grammar": f"Please correct any grammar, spelling, punctuation, and syntax errors in the following text. Maintain the original meaning and style:\n\n{text}",
        "explain": f"Please provide a clear and detailed explanation of the following text. Break down complex concepts and make it easier to understand:\n\n{text}"
    }
    return prompts.get(mode, prompts["rewrite"])

def call_together_ai(prompt):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": MODEL_NAME,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        app.logger.debug(f"Making API request to Together AI with model: {MODEL_NAME}")
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error("Together AI API request timed out")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Together AI API request failed: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Unexpected error calling Together AI: {str(e)}")
        return None

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/process', methods=['POST'])
def process_text():
    """Process text using AI based on selected mode"""
    try:
        # Get form data
        text = request.form.get('text', '').strip()
        mode = request.form.get('mode', 'rewrite')
        
        # Validate input
        if not text:
            return jsonify({
                'success': False,
                'error': 'Please enter some text to process.'
            })
        
        if len(text) > 10000:
            return jsonify({
                'success': False,
                'error': 'Text must be 10,000 characters or less.'
            })
        
        if mode not in ['summarize', 'expand', 'rewrite', 'fix_grammar', 'explain']:
            return jsonify({
                'success': False,
                'error': 'Invalid processing mode selected.'
            })
        
        # Generate prompt and call AI
        prompt = get_ai_prompt(mode, text)
        ai_response = call_together_ai(prompt)
        
        if ai_response is None:
            return jsonify({
                'success': False,
                'error': 'AI processing failed. Please check your API key and try again.'
            })
        
        # Prepare response data
        original_length = len(text)
        processed_length = len(ai_response)
        
        mode_names = {
            'summarize': 'Summarize',
            'expand': 'Expand',
            'rewrite': 'Rewrite',
            'fix_grammar': 'Fix Grammar',
            'explain': 'Explain'
        }
        
        return jsonify({
            'success': True,
            'result': {
                'original_text': text,
                'processed_text': ai_response,
                'mode': mode_names[mode],
                'original_length': original_length,
                'processed_length': processed_length
            }
        })
        
    except Exception as e:
        app.logger.error(f"Error processing text: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An unexpected error occurred. Please try again.'
        })

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    app.logger.error(f"Internal server error: {str(error)}")
    return render_template('index.html'), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
