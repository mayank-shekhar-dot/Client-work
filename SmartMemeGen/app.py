import os
import logging
import requests
import base64
import json
import time
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

# Logging
logging.basicConfig(level=logging.DEBUG)

# Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "smartmemegen-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
CORS(app)

# API keys
TOGETHER_AI_API_KEY = os.getenv("TOGETHER_AI_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")

# API URLs
TOGETHER_AI_URL = "https://api.together.xyz/v1/chat/completions"
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

# Blocked keywords
BLOCKED_KEYWORDS = [
    'nude', 'naked', 'nsfw', 'sexual', 'explicit', 'violent', 'gore', 'blood',
    'weapon', 'gun', 'knife', 'kill', 'death', 'suicide', 'hate', 'racist',
    'nazi', 'terrorist', 'bomb', 'drug', 'cocaine', 'heroin', 'porn', 'sex'
]

def moderate_content(text):
    text_lower = text.lower()
    for keyword in BLOCKED_KEYWORDS:
        if keyword in text_lower:
            return False, f"Blocked word: {keyword}"
    return True, "OK"

def generate_meme_caption(topic):
    headers = {
        "Authorization": f"Bearer {TOGETHER_AI_API_KEY}",
        "Content-Type": "application/json"
    }

    messages = [
        {"role": "system", "content": "You are a meme generator. Only return JSON with 'top' and 'bottom'."},
        {"role": "user", "content": f"Generate a meme about {topic}. Return: {{\"top\": \"...\", \"bottom\": \"...\"}}"}
    ]

    payload = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": messages,
        "max_tokens": 150,
        "temperature": 0.7
    }

    try:
        res = requests.post(TOGETHER_AI_URL, headers=headers, json=payload, timeout=30)
        if res.status_code == 200:
            raw = res.json()["choices"][0]["message"]["content"]
            json_start = raw.find("{")
            json_end = raw.rfind("}") + 1
            if json_start != -1:
                try:
                    return json.loads(raw[json_start:json_end])
                except:
                    lines = raw.strip().split("\n")
                    return {
                        "top": lines[0] if len(lines) > 0 else "TOP TEXT",
                        "bottom": lines[1] if len(lines) > 1 else "BOTTOM TEXT"
                    }
        raise Exception(f"Together error: {res.status_code} - {res.text}")
    except Exception as e:
        app.logger.error(f"Caption error: {str(e)}")
        return {"top": f"MEME ABOUT {topic.upper()}", "bottom": "CAPTION GENERATION FAILED"}

def generate_image_with_stability(prompt, style="realistic"):
    if not STABILITY_API_KEY:
        raise Exception("Stability API key not set")

    styles = {
        "realistic": prompt + ", photorealistic, meme style",
        "cartoon": prompt + ", cartoon style, meme illustration",
        "vintage": prompt + ", vintage meme, retro look",
        "chaotic": prompt + ", chaotic, absurd meme"
    }

    final_prompt = styles.get(style, prompt)

    headers = {
        "Authorization": f"Bearer {STABILITY_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "text_prompts": [{"text": final_prompt, "weight": 1}],
        "cfg_scale": 7,
        "height": 1024,
        "width": 1024,
        "samples": 1,
        "steps": 30
    }

    try:
        res = requests.post(STABILITY_API_URL, headers=headers, json=payload, timeout=60)
        if res.status_code == 200:
            return res.json()["artifacts"][0]["base64"]
        raise Exception(f"Stability error: {res.status_code} - {res.text}")
    except Exception as e:
        raise Exception(f"Image generation failed: {str(e)}")

@app.route('/')
def serve_index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate-captions', methods=['POST'])
def caption_endpoint():
    try:
        data = request.get_json()
        topic = data.get('topic', '').strip()
        if not topic:
            return jsonify({'error': 'Topic is required'}), 400
        safe, msg = moderate_content(topic)
        if not safe:
            return jsonify({'error': f'Blocked: {msg}'}), 400
        captions = generate_meme_caption(topic)
        return jsonify({'success': True, 'captions': captions})
    except Exception as e:
        return jsonify({'error': f'Caption error: {str(e)}'}), 500

@app.route('/api/generate-image', methods=['POST'])
def image_endpoint():
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        style = data.get('style', 'realistic')
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        safe, msg = moderate_content(prompt)
        if not safe:
            return jsonify({'error': f'Blocked: {msg}'}), 400
        image_data = generate_image_with_stability(prompt, style)
        return jsonify({
            'success': True,
            'image': f"data:image/png;base64,{image_data}",
            'prompt': prompt,
            'style': style
        })
    except Exception as e:
        return jsonify({'error': f'Image error: {str(e)}'}), 500

@app.route('/api/random-prompt', methods=['GET'])
def random_prompt():
    prompts = [
        "office meetings that could have been emails",
        "monday morning energy",
        "trying to adult responsibly",
        "coffee addiction problems",
        "social media vs reality",
        "diet plans vs actual eating"
    ]
    import random
    return jsonify({'prompt': random.choice(prompts)})

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
