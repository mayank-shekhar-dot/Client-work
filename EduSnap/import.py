from flask import Flask, request, jsonify, render_template
import requests
import os

app = Flask(__name__)

BLACKBOX_API_KEY = os.environ.get("BLACKBOX_API_KEY")  # Set your Blackbox API key in env variable

@app.route('/')
def home():
    return render_template('he.html')

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    prompt = data.get('prompt', '')

    # Call Blackbox API for code generation
    headers = {
        "Authorization": f"Bearer {BLACKBOX_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "prompt": f"Generate a full HTML website based on this prompt: {prompt}",
        "model": "code-generation",
        "max_output_tokens": 1000
    }
    response = requests.post("https://api.blackbox.ai/v1/code", json=payload, headers=headers)
    
    if response.status_code == 200:
        code = response.json().get("output", "")
    else:
        code = f"Error: {response.text}"

    return jsonify({"code": code})

if __name__ == "__main__":
    app.run(debug=True)
