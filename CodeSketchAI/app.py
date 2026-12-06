import os
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/completions"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/process', methods=['POST'])
def process():
    data = request.json
    user_input = data.get("input", "")
    task = data.get("task", "Generate")

    prefixes = {
        "Generate": "Write a program that ",
        "Explain": "Explain this code:\n",
        "Debug": "Fix the bugs in this code:\n",
        "Optimize": "Refactor and optimize this code:\n"
    }
    prompt = prefixes.get(task, "") + user_input

    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",  # or another code model
        "prompt": prompt,
        "max_tokens": 512,
        "temperature": 0.7,
        "top_p": 0.7
    }

    try:
        res = requests.post(TOGETHER_API_URL, headers=headers, json=body)
        res.raise_for_status()
        text = res.json()['choices'][0]['text'].strip()
        return jsonify({"result": text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
