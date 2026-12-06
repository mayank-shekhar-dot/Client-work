import os
import logging
import requests
from flask import Flask, render_template, request, jsonify

# Logging config
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "promptvista-secret")

# Together AI settings
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
TOGETHER_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Available modes
MODES = {
    "generate": {
        "name": "Generate",
        "description": "Generate creative and comprehensive content",
        "system_prompt": "You are a helpful AI assistant. Generate a detailed response for the user's input."
    },
    "rewrite": {
        "name": "Rewrite",
        "description": "Rewrite the input to improve clarity and tone",
        "system_prompt": "You are a writing assistant. Rewrite the input text to enhance clarity and flow."
    },
    "explain": {
        "name": "Explain",
        "description": "Explain the concept in simple terms",
        "system_prompt": "You are a teacher. Explain the topic clearly and concisely with examples."
    },
    "summarize": {
        "name": "Summarize",
        "description": "Summarize the text concisely",
        "system_prompt": "You are a summarizer. Summarize the input text accurately and briefly."
    },
    "fix": {
        "name": "Fix",
        "description": "Correct grammar and spelling issues",
        "system_prompt": "You are an editor. Fix grammar, punctuation, and clarity issues in the text."
    },
    "expand": {
        "name": "Expand",
        "description": "Add more detail to the given input",
        "system_prompt": "You are a content enhancer. Expand the idea with more examples and explanation."
    },
    "plan": {
        "name": "Plan",
        "description": "Create a structured outline or strategy",
        "system_prompt": "You are a planner. Create a step-by-step outline or plan for the user's topic."
    }
}

@app.route('/')
def index():
    return render_template('index.html', modes=MODES)

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.get_json()
        prompt = data.get("prompt", "").strip()
        mode_key = data.get("mode", "generate")

        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400

        if mode_key not in MODES:
            return jsonify({"error": "Invalid mode selected"}), 400

        system_prompt = MODES[mode_key]["system_prompt"]

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": TOGETHER_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1024,
            "temperature": 0.7,
            "top_p": 0.9
        }

        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            return jsonify({"response": content, "mode": MODES[mode_key]["name"]})
        else:
            logger.error(f"Together AI Error {response.status_code}: {response.text}")
            return jsonify({"error": f"API Error: {response.status_code}"}), 500

    except Exception as e:
        logger.exception("Unexpected server error")
        return jsonify({"error": "Unexpected server error"}), 500

if __name__ == '__main__':
    app.run(debug=True)
