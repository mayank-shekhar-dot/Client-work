# /backend/app.py
from flask import Flask, request, jsonify, send_from_directory
import requests
import os

app = Flask(__name__)

TOGETHER_API_KEY = "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"
TOGETHER_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1",

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/search', methods=['POST'])
def search():
    data = request.get_json()
    query = data.get("query", "").strip()

    if not query:
        return jsonify({"answer": "❌ Please enter a valid search query."})

    prompt = f"Answer this as if you're a smart search engine:\n\nQuery: {query}\n\nAnswer:"

    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    json_data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "prompt": prompt,
        "max_tokens": 300,
        "temperature": 0.7,
        "top_p": 0.9,
        "stop": None
    }

    response = requests.post("https://api.together.xyz/v1/completions", headers=headers, json=json_data)

    if response.status_code == 200:
        answer = response.json()["choices"][0]["text"].strip()
        return jsonify({"answer": answer})
    else:
        return jsonify({"answer": "⚠️ Could not get response from AI model."})

if __name__ == '__main__':
    app.run(debug=True)
