import os
import base64
import logging
import requests
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
TOGETHER_MODEL = "meta-llama/Llama-3-8b-chat-hf"  # ✅ stable supported model

# In-memory storage
chat_history = []

def call_together_ai(messages):
    """Send messages to Together AI chat model"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": TOGETHER_MODEL,
            "messages": messages,
            "max_tokens": 2048,
            "temperature": 0.7
        }

        logger.debug(f"Sending to Together API: {payload}")
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        response.raise_for_status()

        data = response.json()
        logger.debug(f"Response: {data}")

        if 'choices' in data and len(data['choices']) > 0:
            return data['choices'][0]['message']['content']
        return "No response from model."

    except requests.RequestException as e:
        logger.error(f"Request failed: {e}")
        return f"API Error: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return f"Error: {str(e)}"


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/api/generate-code', methods=['POST'])
def generate_code():
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')

        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400

        messages = [
            {"role": "system", "content": "You are a professional frontend developer. Generate clean, responsive HTML/CSS/JS code based on the user's request. Return only code, no explanation."},
            {"role": "user", "content": f"Create a frontend interface for: {prompt}"}
        ]

        response = call_together_ai(messages)

        chat_history.append({
            "type": "text",
            "prompt": prompt,
            "response": response,
            "timestamp": datetime.now().isoformat()
        })

        return jsonify({'code': response})
    except Exception as e:
        logger.error(f"Error in generate_code: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-from-image', methods=['POST'])
def generate_from_image():
    try:
        data = request.get_json()
        image_data = data.get('image', '')

        if not image_data:
            return jsonify({'error': 'Image data is required'}), 400

        # Simulate vision using generic instruction (Together doesn't support base64 vision input yet)
        prompt = "This is a user-submitted UI sketch. Generate clean HTML/CSS/JS code that recreates the layout."

        messages = [
            {"role": "system", "content": "You are a frontend developer who interprets UI sketches into responsive HTML/CSS/JS. Provide only the code."},
            {"role": "user", "content": prompt}
        ]

        response = call_together_ai(messages)

        chat_history.append({
            "type": "image",
            "prompt": "[Image Sketch]",
            "response": response,
            "timestamp": datetime.now().isoformat()
        })

        return jsonify({'code': response})
    except Exception as e:
        logger.error(f"Error in generate_from_image: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/explain-code', methods=['POST'])
def explain_code():
    try:
        data = request.get_json()
        code = data.get('code', '')

        if not code:
            return jsonify({'error': 'Code is required'}), 400

        messages = [
            {"role": "system", "content": "You are an expert web developer. Explain the following code simply."},
            {"role": "user", "content": f"Explain this code:\n\n{code}"}
        ]

        explanation = call_together_ai(messages)

        chat_history.append({
            "type": "explain",
            "prompt": code,
            "response": explanation,
            "timestamp": datetime.now().isoformat()
        })

        return jsonify({'explanation': explanation})
    except Exception as e:
        logger.error(f"Error in explain_code: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/history', methods=['GET'])
def get_history():
    try:
        recent = sorted(chat_history, key=lambda x: x['timestamp'], reverse=True)[:10]
        return jsonify({'history': recent})
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/history', methods=['DELETE'])
def clear_history():
    try:
        global chat_history
        chat_history = []
        return jsonify({'message': 'History cleared.'})
    except Exception as e:
        logger.error(f"Error clearing history: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "running",
        "api_key_set": bool(TOGETHER_API_KEY),
        "timestamp": datetime.now().isoformat()
    })


if __name__ == '__main__':
    logger.info("Launching CodeSketchAI backend...")
    app.run(host='0.0.0.0', port=5000, debug=True)
