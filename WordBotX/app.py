import os
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "wordbot-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_text():
    try:
        data = request.get_json()
        
        if not data or 'text' not in data or 'mode' not in data:
            return jsonify({'error': 'Missing required fields: text and mode'}), 400
        
        input_text = data['text']
        mode = data['mode']
        
        # Define prompts
        prompts = {
            'rewrite': f"Rewrite the following text in a clear and improved way:\n\n{input_text}",
            'expand': f"Expand and elaborate on the following text with more details and examples:\n\n{input_text}",
            'summarize': f"Summarize the following text concisely:\n\n{input_text}",
            'paraphrase': f"Paraphrase the following text using different words while maintaining the same meaning:\n\n{input_text}",
            'creative': f"Rewrite the following text in a creative and engaging way:\n\n{input_text}",
            'professional': f"Rewrite the following text in a professional tone:\n\n{input_text}",
            'casual': f"Rewrite the following text in a casual, friendly tone:\n\n{input_text}"
        }

        prompt = prompts.get(mode, prompts['rewrite'])

        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': MODEL_NAME,
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are a helpful writing assistant. Provide clear, well-written responses.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.7,
            'top_p': 0.9,
            'stream': False
        }

        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            generated_text = result['choices'][0]['message']['content']
            return jsonify({
                'success': True,
                'generated_text': generated_text,
                'mode': mode,
                'original_text': input_text
            })
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': f'API request failed with status {response.status_code}',
                'details': response.text
            }), 500

    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timeout. Please try again.'}), 408
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({'error': f'Network error: {str(e)}'}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': f'An unexpected error occurred: {str(e)}'}), 500

@app.route('/api/templates', methods=['GET'])
def get_templates():
    templates = {
        'email': {
            'name': 'Professional Email',
            'template': 'Subject: [Your Subject]\n\nDear [Recipient],\n\n[Your message here]\n\nBest regards,\n[Your name]'
        },
        'blog': {
            'name': 'Blog Post',
            'template': '# [Your Title]\n\n## Introduction\n[Hook your readers]\n\n## Main Content\n[Your main points]\n\n## Conclusion\n[Wrap up your thoughts]'
        },
        'story': {
            'name': 'Short Story',
            'template': 'Once upon a time, in [setting], there was [character] who [initial situation]...'
        },
        'report': {
            'name': 'Report',
            'template': '# [Report Title]\n\n## Executive Summary\n[Brief overview]\n\n## Findings\n[Your findings]\n\n## Recommendations\n[Your recommendations]'
        },
        'letter': {
            'name': 'Formal Letter',
            'template': '[Your Address]\n[Date]\n\n[Recipient Address]\n\nDear [Recipient],\n\n[Your message]\n\nSincerely,\n[Your name]'
        }
    }
    return jsonify({'templates': templates})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
