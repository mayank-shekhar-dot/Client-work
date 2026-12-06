import os
import json
import logging
import base64
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS
import requests
from openai import OpenAI

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dream-machine-secret-key")
CORS(app)

# API Configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-dROIRq9tRgduN73CzlKARmPQreb8Mlm58g3ANvo7AxgejeJ5")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-key-here")

import openai

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")

openai.api_key = TOGETHER_API_KEY
openai.api_base = "https://api.together.xyz/v1"


# Stability AI endpoints
STABILITY_BASE_URL = "https://api.stability.ai"
STABILITY_GENERATE_URL = f"{STABILITY_BASE_URL}/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def index():
    return render_template('index.html')
    

@app.route('/generate-dream', methods=['POST'])
def generate_dream():
    """Generate dream image and story based on user input"""
    try:
        data = request.get_json()
        dream_text = data.get('dream_text', '')
        dream_filter = data.get('filter', 'Fantasy')
        
        if not dream_text:
            return jsonify({'error': 'Dream description is required'}), 400
        
        # Enhance prompt based on filter
        enhanced_prompt = enhance_dream_prompt(dream_text, dream_filter)
        
        # Generate dream image
        image_result = generate_dream_image(enhanced_prompt)
        
        # Generate dream story
        story_result = generate_dream_story(dream_text, dream_filter)
        
        return jsonify({
            'success': True,
            'image_url': image_result.get('url'),
            'story': story_result,
            'enhanced_prompt': enhanced_prompt,
            'original_prompt': dream_text,
            'filter': dream_filter
        })
        
    except Exception as e:
        logging.error(f"Error generating dream: {str(e)}")
        return jsonify({'error': f'Failed to generate dream: {str(e)}'}), 500

@app.route('/enhance-prompt', methods=['POST'])
def enhance_prompt():
    """Enhance user's dream prompt with GPT"""
    try:
        data = request.get_json()
        original_prompt = data.get('prompt', '')
        
        if not original_prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        enhanced = enhance_dream_prompt(original_prompt)
        
        return jsonify({
            'success': True,
            'enhanced_prompt': enhanced,
            'original_prompt': original_prompt
        })
        
    except Exception as e:
        logging.error(f"Error enhancing prompt: {str(e)}")
        return jsonify({'error': f'Failed to enhance prompt: {str(e)}'}), 500

def enhance_dream_prompt(dream_text, dream_filter="Fantasy"):
    """Enhance dream prompt using OpenAI GPT"""
    try:
        filter_styles = {
            "Lucid": "vivid, conscious dreaming, bright colors, clear details, surreal awareness",
            "Fantasy": "magical, mythical creatures, enchanted landscapes, ethereal beauty",
            "Nightmare": "dark, mysterious, shadowy figures, gothic atmosphere, haunting elements",
            "Cyber World": "futuristic, neon lights, digital landscapes, cyberpunk aesthetics, tech noir"
        }
        
        style_description = filter_styles.get(dream_filter, filter_styles["Fantasy"])
        
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": f"You are a dream visualization expert. Transform the user's dream description into a detailed, vivid prompt for image generation. Incorporate {style_description} elements. Make it artistic and visually compelling while staying true to the original dream concept. Keep it under 200 words."
                },
                {
                    "role": "user",
                    "content": f"Enhance this dream description for image generation: {dream_text}"
                }
            ]
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logging.error(f"Error enhancing prompt: {str(e)}")
        return dream_text  # Return original if enhancement fails

def generate_dream_image(prompt):
    """Generate dream image using Stability AI"""
    try:
        headers = {
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "text_prompts": [
                {
                    "text": prompt,
                    "weight": 1
                }
            ],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "samples": 1,
            "steps": 20,
            "style_preset": "fantasy-art"
        }
        
        response = requests.post(STABILITY_GENERATE_URL, headers=headers, json=payload)
        
        if response.status_code != 200:
            logging.error(f"Stability AI error: {response.status_code} - {response.text}")
            raise Exception(f"Stability AI API error: {response.status_code}")
        
        data = response.json()
        
        if 'artifacts' in data and len(data['artifacts']) > 0:
            # Convert base64 to data URL
            image_data = data['artifacts'][0]['base64']
            image_url = f"data:image/png;base64,{image_data}"
            return {'url': image_url}
        else:
            raise Exception("No image generated by Stability AI")
            
    except Exception as e:
        logging.error(f"Error generating image: {str(e)}")
        # Return a placeholder or error image
        return {'url': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNTEyIiBoZWlnaHQ9IjUxMiIgdmlld0JveD0iMCAwIDUxMiA1MTIiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSI1MTIiIGhlaWdodD0iNTEyIiBmaWxsPSIjMTkxOTFhIi8+Cjx0ZXh0IHg9IjI1NiIgeT0iMjU2IiBmaWxsPSIjNjY2NjY2IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iLjNlbSIgZm9udC1zaXplPSIyNCI+RHJlYW0gSW1hZ2UgVW5hdmFpbGFibGU8L3RleHQ+Cjwvc3ZnPg=='}

def generate_dream_story(dream_text, dream_filter):
    """Generate dream story/interpretation using OpenAI"""
    try:
        filter_themes = {
            "Lucid": "conscious control, awareness within the dream, reality-bending possibilities",
            "Fantasy": "magical elements, mythical significance, enchanted meanings",
            "Nightmare": "hidden fears, psychological symbolism, transformative challenges",
            "Cyber World": "digital consciousness, technological metaphors, future possibilities"
        }
        
        theme = filter_themes.get(dream_filter, filter_themes["Fantasy"])
        
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": f"You are a dream interpreter who creates beautiful, insightful stories about dreams. Write a short, poetic interpretation of the user's dream, incorporating themes of {theme}. Make it mystical, meaningful, and uplifting. Keep it between 100-150 words."
                },
                {
                    "role": "user",
                    "content": f"Interpret this dream: {dream_text}"
                }
            ]
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logging.error(f"Error generating story: {str(e)}")
        return "Your dream holds mysteries waiting to be discovered. Each symbol and scene carries deep meaning, reflecting your inner journey and subconscious wisdom. Let this vision guide you toward understanding and growth."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
