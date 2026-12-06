import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
from difflib import SequenceMatcher

# Enable logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI API Config
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

class TextRewriter:
    def __init__(self, api_key):
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def build_prompt(self, text, style, tone, depth, mode):
        prompt = f"""
Rewrite the following text with these specifications:

Original: "{text}"
Style: {style}
Tone: {tone}
Depth: {depth}
Mode: {mode}

Use clean formatting. Return rewritten version only.
"""
        return prompt

    def call_model(self, prompt, max_tokens=500):
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": "You are an expert rewriter."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7
        }
        try:
            response = requests.post(TOGETHER_API_URL, headers=self.headers, json=payload)
            response.raise_for_status()
            result = response.json()
            return result['choices'][0]['message']['content'].strip()
        except Exception as e:
            return f"Error: {e}"

    def highlight_changes(self, original, rewritten):
        def diff_words(a, b):
            matcher = SequenceMatcher(None, a.split(), b.split())
            changes = []
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                if tag != 'equal':
                    changes.append({
                        "type": tag,
                        "from": ' '.join(a.split()[i1:i2]),
                        "to": ' '.join(b.split()[j1:j2])
                    })
            return changes
        return diff_words(original, rewritten)

rewriter = TextRewriter(api_key=TOGETHER_API_KEY)

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/rewrite', methods=['POST'])
def rewrite_text():
    data = request.get_json()
    text = data.get('text', '')
    style = data.get('style', 'formal')
    tone = data.get('tone', 'neutral')
    depth = data.get('depth', 'medium')
    mode = data.get('mode', 'Blog Enhancer')

    prompt = rewriter.build_prompt(text, style, tone, depth, mode)
    rewritten = rewriter.call_model(prompt)
    changes = rewriter.highlight_changes(text, rewritten)

    return jsonify({
        'original': text,
        'rewritten': rewritten,
        'changes': changes
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
