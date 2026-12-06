import os
import json
import logging
from flask import Flask, render_template_string, request, jsonify, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "neon-sticky-notes-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_message="You are a helpful AI assistant."):
    """Call Together AI API for various AI features"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 512,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content']
    except Exception as e:
        logging.error(f"Together AI API error: {e}")
        return f"Error: Unable to process AI request - {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai/generate-idea', methods=['POST'])
def generate_idea():
    """Generate creative ideas using AI"""
    data = request.get_json()
    topic = data.get('topic', 'creative ideas')
    
    prompt = f"Generate 3 creative and unique ideas related to: {topic}. Keep each idea concise and actionable."
    system_message = "You are a creative brainstorming assistant. Generate innovative and practical ideas."
    
    result = call_together_ai(prompt, system_message)
    return jsonify({"ideas": result})

@app.route('/api/ai/summarize', methods=['POST'])
def summarize_text():
    """Summarize note content using AI"""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({"summary": "No text provided to summarize."})
    
    prompt = f"Summarize the following text in 2-3 concise sentences: {text}"
    system_message = "You are a helpful assistant that creates clear, concise summaries."
    
    result = call_together_ai(prompt, system_message)
    return jsonify({"summary": result})

@app.route('/api/ai/rephrase', methods=['POST'])
def rephrase_text():
    """Rephrase text using AI"""
    data = request.get_json()
    text = data.get('text', '')
    style = data.get('style', 'professional')
    
    if not text:
        return jsonify({"rephrased": "No text provided to rephrase."})
    
    prompt = f"Rephrase the following text in a {style} style: {text}"
    system_message = f"You are a writing assistant. Rephrase text to be {style} while maintaining the original meaning."
    
    result = call_together_ai(prompt, system_message)
    return jsonify({"rephrased": result})

@app.route('/api/ai/expand', methods=['POST'])
def expand_text():
    """Expand text with more details using AI"""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({"expanded": "No text provided to expand."})
    
    prompt = f"Expand the following text with more details and context: {text}"
    system_message = "You are a helpful assistant that adds relevant details and context to expand ideas."
    
    result = call_together_ai(prompt, system_message)
    return jsonify({"expanded": result})

@app.route('/api/ai/translate', methods=['POST'])
def translate_text():
    """Translate text using AI"""
    data = request.get_json()
    text = data.get('text', '')
    target_language = data.get('language', 'Spanish')
    
    if not text:
        return jsonify({"translated": "No text provided to translate."})
    
    prompt = f"Translate the following text to {target_language}: {text}"
    system_message = f"You are a professional translator. Translate accurately to {target_language}."
    
    result = call_together_ai(prompt, system_message)
    return jsonify({"translated": result})

@app.route('/api/ai/auto-tag', methods=['POST'])
def auto_tag():
    """Generate tags for notes using AI"""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({"tags": []})
    
    prompt = f"Generate 3-5 relevant tags for the following text. Return only the tags separated by commas: {text}"
    system_message = "You are a tagging assistant. Generate relevant, concise tags for content organization."
    
    result = call_together_ai(prompt, system_message)
    tags = [tag.strip() for tag in result.split(',') if tag.strip()]
    return jsonify({"tags": tags[:5]})  # Limit to 5 tags

@app.route('/api/daily-prompt', methods=['GET'])
def daily_prompt():
    """Get a daily creative prompt"""
    prompts = [
        "What would you do if you had unlimited resources for one day?",
        "Describe a world where emotions have colors.",
        "What skill would you master instantly and why?",
        "If you could have dinner with any historical figure, who would it be?",
        "What's one small change that could improve your daily routine?",
        "Imagine a day without technology. How would you spend it?",
        "What's a problem you'd love to solve for humanity?",
        "If you could live in any time period, which would you choose?",
        "What's something new you'd like to learn this year?",
        "Describe your ideal creative workspace."
    ]
    
    import random
    prompt = random.choice(prompts)
    return jsonify({"prompt": prompt})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
