import os
import logging
import requests
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app)
app.secret_key = os.environ.get("SESSION_SECRET", "ultraprompt-secret-key")

# ✅ Together AI settings
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/completions"  # for non-chat models
MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"  # free working model

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

# ✅ Optional: prompt type formatting
def format_prompt(task, input_text):
    tasks = {
        "Test": input_text,
        "Improve": f"Improve this prompt:\n\n{input_text}",
        "Explain": f"Explain the following prompt in detail:\n\n{input_text}",
        "Rewrite": f"Rewrite this prompt to make it clearer:\n\n{input_text}",
        "Shorten": f"Shorten this prompt while preserving meaning:\n\n{input_text}",
        "Extend": f"Add more detail and depth to this prompt:\n\n{input_text}"
    }
    return tasks.get(task, input_text)

@app.route('/process', methods=['POST'])
def process():
    try:
        data = request.get_json()
        prompt = data.get("input", "")
        task = data.get("task", "Test")

        if not prompt:
            return jsonify({"error": "Prompt cannot be empty."}), 400

        full_prompt = format_prompt(task, prompt)

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": MODEL,
            "prompt": full_prompt,
            "max_tokens": 512,
            "temperature": 0.7,
            "top_p": 0.9
        }

        res = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        res.raise_for_status()
        result = res.json()

        if "choices" in result and len(result["choices"]) > 0:
            return jsonify({"result": result["choices"][0]["text"].strip()})
        else:
            return jsonify({"error": "No AI response generated."}), 500

    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timed out."}), 504
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {e}")
        return jsonify({"error": "Network error while connecting to Together AI."}), 502
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return jsonify({"error": "Server error."}), 500

@app.route('/')
def home():
    return "UltraPrompt Backend Running"

if __name__ == '__main__':
    app.run(debug=True)
