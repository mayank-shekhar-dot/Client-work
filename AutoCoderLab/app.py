import os
import logging
import requests
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "autocoderlab-secret-key")
CORS(app)

# Together AI API config
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/process-code', methods=['POST'])
def process_code():
    try:
        data = request.json
        mode = data.get('mode')
        language = data.get('language', 'python')
        user_input = data.get('input', '')

        if not mode or not user_input:
            return jsonify({'error': 'Missing required fields'}), 400

        prompt = create_prompt(mode, language, user_input)

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant for writing and debugging code."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.1,
            "top_p": 0.9,
            "stream": False
        }

        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            generated_code = result['choices'][0]['message']['content']
            return jsonify({
                'success': True,
                'code': generated_code,
                'language': language
            })
        else:
            logging.error(f"Together API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'API error', 'details': response.text}), 500

    except Exception as e:
        logging.error(f"Error processing code: {str(e)}")
        return jsonify({'error': f'Failed to process request: {str(e)}'}), 500

def create_prompt(mode, language, user_input):
    if mode == 'generate':
        return f"""You are an expert {language} programmer. Generate clean, well-documented {language} code based on this description:

{user_input}

Requirements:
- Write complete, functional code
- Include comments explaining key parts
- Follow {language} best practices
- Make the code production-ready

Provide only the code:"""

    elif mode == 'fix':
        return f"""You are an expert {language} debugger. Analyze this {language} code and fix any bugs or issues:

{user_input}

Requirements:
- Identify and fix all bugs
- Improve code quality and performance
- Add comments explaining the fixes
- Keep the original functionality intact

Provide only the corrected code:"""

    elif mode == 'explain':
        return f"""You are an expert {language} instructor. Explain this {language} code in simple, clear terms:

{user_input}

Requirements:
- Explain what the code does step by step
- Describe the purpose of key functions/methods
- Mention any important concepts or patterns used
- Keep explanations beginner-friendly

Provide a detailed explanation:"""

    elif mode == 'format':
        return f"""You are an expert {language} code formatter. Clean and beautify this {language} code:

{user_input}

Requirements:
- Apply proper indentation and spacing
- Follow {language} style conventions
- Organize imports and declarations
- Add meaningful comments where needed
- Ensure consistent formatting throughout

Provide only the formatted code:"""

    else:
        return f"Process this {language} code: {user_input}"

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'AutoCoderLab Backend'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
