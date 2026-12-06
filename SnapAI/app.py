import os
import logging
import requests
import base64
from flask import Flask, request, jsonify, render_template

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "snapai-secret-key")

# API Keys from environment variables
TOGETHER_AI_API_KEY = os.environ.get("TOGETHER_AI_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
STABILITY_AI_API_KEY = os.environ.get("STABILITY_AI_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")

# Together AI API configuration
TOGETHER_AI_BASE_URL = "https://api.together.xyz/v1"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Stability AI configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-v1-6/text-to-image"

def generate_image_with_stability(prompt, style_preset=None, width=1024, height=1024, cfg_scale=7, steps=30, samples=1):
    """
    Generate image using Stability AI API
    """
    try:
        headers = {
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        data = {
            "text_prompts": [{"text": prompt}],
            "cfg_scale": cfg_scale,
            "height": height,
            "width": width,
            "steps": steps,
            "samples": samples
        }
        
        if style_preset:
            data["style_preset"] = style_preset
        
        response = requests.post(STABILITY_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            response_data = response.json()
            if "artifacts" in response_data and len(response_data["artifacts"]) > 0:
                # Return base64 encoded image
                return response_data["artifacts"][0]["base64"]
            else:
                logging.error("No artifacts found in response")
                return None
        else:
            logging.error(f"API request failed with status {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        logging.error(f"Error generating image: {str(e)}")
        return None


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate-text', methods=['POST'])
def generate_text():
    try:
        data = request.json
        prompt = data.get('prompt', '').strip()
        mode = data.get('mode', 'Generate')

        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400

        system_prompts = {
            'Generate': 'You are a helpful AI assistant. Generate a comprehensive response to the user\'s request.',
            'Rewrite': 'You are a professional writer. Rewrite the following text to improve clarity, style, and readability.',
            'Explain': 'You are an expert teacher. Explain the following topic in detail with examples.',
            'Summarize': 'You are a skilled summarizer. Provide a concise summary of the following text.',
            'Fix': 'You are a proofreader and editor. Fix any grammar, spelling, or formatting issues in the following text.',
            'Expand': 'You are a content creator. Expand on the following topic with additional details and examples.',
            'Plan': 'You are a strategic planner. Create a detailed plan or outline for the following request.'
        }

        system_prompt = system_prompts.get(mode, system_prompts['Generate'])

        headers = {
            'Authorization': f'Bearer {TOGETHER_AI_API_KEY}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': MODEL_NAME,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': prompt}
            ],
            'max_tokens': 1024,
            'temperature': 0.7,
            'top_p': 0.9
        }

        response = requests.post(
            f'{TOGETHER_AI_BASE_URL}/chat/completions',
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()
            generated_text = result['choices'][0]['message']['content']
            return jsonify({'success': True, 'text': generated_text})
        else:
            app.logger.error(f'Together AI API error: {response.status_code} - {response.text}')
            return jsonify({'error': f'API Error: {response.status_code}'}), 500

    except requests.RequestException as e:
        app.logger.error(f'Network error: {str(e)}')
        return jsonify({'error': 'Network error occurred'}), 500
    except Exception as e:
        app.logger.error(f'Unexpected error: {str(e)}')
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    try:
        data = request.json
        prompt = data.get('prompt', '').strip()

        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400

        headers = {
            'Authorization': f'Bearer {STABILITY_AI_API_KEY}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        payload = {
            'text_prompts': [
                {'text': prompt, 'weight': 1}
            ],
            'cfg_scale': 7,
            'height': 512,
            'width': 512,
            'samples': 1,
            'steps': 30
        }

        response = requests.post(
            STABILITY_AI_IMAGE_GEN_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            result = response.json()
            image_data = result['artifacts'][0]['base64']
            return jsonify({'success': True, 'image': image_data})
        else:
            app.logger.error(f'Stability AI API error: {response.status_code} - {response.text}')
            return jsonify({'error': f'API Error: {response.status_code}'}), 500

    except requests.RequestException as e:
        app.logger.error(f'Network error: {str(e)}')
        return jsonify({'error': 'Network error occurred'}), 500
    except Exception as e:
        app.logger.error(f'Unexpected error: {str(e)}')
        return jsonify({'error': 'An unexpected error occurred'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
