import os
import logging
import re
from flask import Flask, request, jsonify, send_from_directory
import requests
import base64
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# API configurations
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")

# Model configurations
MODELS = {
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
}

# Content moderation keywords
UNSAFE_KEYWORDS = [
    'violence', 'nsfw', 'adult', 'explicit', 'harmful', 'illegal', 
    'hate', 'offensive', 'inappropriate', 'dangerous'
]

def moderate_content(text):
    """Basic content moderation"""
    text_lower = text.lower()
    for keyword in UNSAFE_KEYWORDS:
        if keyword in text_lower:
            return False, f"Content contains inappropriate keyword: {keyword}"
    return True, "Content is safe"

def enhance_prompt_with_booster(prompt, booster):
    """Apply prompt boosters to enhance the user's input"""
    boosters = {
        "steps": f"Please provide a step-by-step response to: {prompt}",
        "simplify": f"Please explain in simple terms: {prompt}",
        "examples": f"Please provide examples when explaining: {prompt}"
    }
    return boosters.get(booster, prompt)

def apply_template(prompt, template):
    """Apply conversation templates"""
    templates = {
        "chat": prompt,
        "code": f"Please provide code solution for: {prompt}",
        "explain": f"Please explain in detail: {prompt}",
        "summarize": f"Please summarize: {prompt}",
        "translate": f"Please translate to English: {prompt}",
        "debug": f"Please help debug this code issue: {prompt}"
    }
    return templates.get(template, prompt)

@app.route('/')
def serve_ui():
    return send_from_directory('templates', 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat requests with Together AI"""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        model_type = data.get('model', 'chat')
        template = data.get('template', 'chat')
        booster = data.get('booster', None)
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Content moderation
        is_safe, moderation_message = moderate_content(prompt)
        if not is_safe:
            return jsonify({'error': moderation_message}), 400
        
        # Apply template and booster
        enhanced_prompt = apply_template(prompt, template)
        if booster:
            enhanced_prompt = enhance_prompt_with_booster(enhanced_prompt, booster)
        
        # Get the appropriate model
        model_name = MODELS.get(model_type, MODELS['chat'])
        
        # Make request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': model_name,
            'messages': [
                {
                    'role': 'user',
                    'content': enhanced_prompt
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.7
        }
        
        response = requests.post(
            'https://api.together.xyz/v1/chat/completions',
            headers=headers,
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            assistant_message = result['choices'][0]['message']['content']
            
            return jsonify({
                'response': assistant_message,
                'model': model_name,
                'template': template,
                'timestamp': datetime.now().isoformat()
            })
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'Failed to get response from AI model'}), 500
            
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    """Handle image generation requests with Stability AI"""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        style = data.get('style', 'realistic')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Content moderation
        is_safe, moderation_message = moderate_content(prompt)
        if not is_safe:
            return jsonify({'error': moderation_message}), 400
        
        # Style mappings for Stability AI
        style_prompts = {
            'realistic': 'photorealistic, high quality, detailed',
            'artistic': 'artistic, creative, stylized',
            'cartoon': 'cartoon style, animated, colorful',
            'portrait': 'portrait style, professional, detailed face',
            'vintage': 'vintage style, retro, classic'
        }
        
        # Enhance prompt with style
        enhanced_prompt = f"{prompt}, {style_prompts.get(style, '')}"
        
        # Make request to Stability AI
        headers = {
            'Authorization': f'Bearer {STABILITY_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'text_prompts': [
                {
                    'text': enhanced_prompt,
                    'weight': 1.0
                }
            ],
            'cfg_scale': 7,
            'height': 512,
            'width': 512,
            'samples': 1,
            'steps': 30
        }
        
        response = requests.post(
            'https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image',
            headers=headers,
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            
            # Get the first generated image
            image_data = result['artifacts'][0]['base64']
            
            return jsonify({
                'image': f"data:image/png;base64,{image_data}",
                'prompt': enhanced_prompt,
                'style': style,
                'timestamp': datetime.now().isoformat()
            })
        else:
            logging.error(f"Stability AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'Failed to generate image'}), 500
            
    except Exception as e:
        logging.error(f"Image generation error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/export-chat', methods=['POST'])
def export_chat():
    """Export chat conversation"""
    try:
        data = request.json
        messages = data.get('messages', [])
        
        # Create a formatted text export
        export_text = "AI Assistant Chat Export\n"
        export_text += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        export_text += "=" * 50 + "\n\n"
        
        for i, message in enumerate(messages, 1):
            export_text += f"Message {i}:\n"
            export_text += f"Type: {message.get('type', 'unknown')}\n"
            export_text += f"Content: {message.get('content', '')}\n"
            if message.get('model'):
                export_text += f"Model: {message.get('model')}\n"
            if message.get('template'):
                export_text += f"Template: {message.get('template')}\n"
            export_text += f"Timestamp: {message.get('timestamp', '')}\n"
            export_text += "-" * 30 + "\n\n"
        
        return jsonify({
            'export_data': export_text,
            'filename': f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        })
        
    except Exception as e:
        logging.error(f"Export error: {str(e)}")
        return jsonify({'error': 'Failed to export chat'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
