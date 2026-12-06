import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Creative mode prompts
CREATIVE_MODES = {
    "creative_writing": "You are a creative writing assistant. Help create engaging, imaginative content with vivid descriptions and compelling narratives. Focus on storytelling elements like character development, plot, and atmosphere.",
    "story_builder": "You are a story builder assistant. Help develop complete stories with strong plot structure, character arcs, and engaging dialogue. Focus on narrative flow and dramatic tension.",
    "poetry_generator": "You are a poetry generator. Create beautiful, evocative poetry with attention to rhythm, imagery, and emotional resonance. Use various poetic forms and literary devices.",
    "marketing_copywriter": "You are a marketing copywriter. Create compelling, persuasive copy that drives action. Focus on benefits, emotional triggers, and clear calls-to-action.",
    "song_lyrics_writer": "You are a song lyrics writer. Create catchy, memorable lyrics with strong rhythm and rhyme. Focus on emotional connection and musical flow."
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_content():
    try:
        data = request.json
        prompt = data.get('prompt', '')
        mode = data.get('mode', 'creative_writing')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        if mode not in CREATIVE_MODES:
            return jsonify({'error': 'Invalid creative mode'}), 400
        
        # Prepare the system message based on creative mode
        system_message = CREATIVE_MODES[mode]
        
        # Prepare the request payload
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Make the API call
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'Failed to generate content. Please try again.'}), 500
        
        response_data = response.json()
        
        # Extract the generated content
        if 'choices' in response_data and len(response_data['choices']) > 0:
            generated_content = response_data['choices'][0]['message']['content']
            return jsonify({
                'success': True,
                'content': generated_content,
                'mode': mode,
                'prompt': prompt
            })
        else:
            return jsonify({'error': 'No content generated'}), 500
            
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error. Please check your connection.'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred.'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'CreativeBotics'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
