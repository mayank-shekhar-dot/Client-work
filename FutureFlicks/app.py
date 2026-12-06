import os
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Set up logging for debugging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "meta-llama/Llama-3-8b-chat-hf"

@app.route('/api/generate', methods=['POST'])
def generate_movie_content():
    """
    Generate movie content using Together AI API
    Accepts: prompt (string), generation_type (string)
    Returns: JSON with generated content
    """
    try:
        data = request.get_json()
        user_prompt = data.get('prompt', '')
        generation_type = data.get('generation_type', 'Plot')
        
        if not user_prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Create system prompts based on generation type
        system_prompts = {
            'Plot': f"You are a creative Hollywood screenwriter. Generate an engaging, detailed movie plot based on this idea: '{user_prompt}'. Include character development, conflict, and resolution. Make it cinematic and compelling. Keep it under 300 words.",
            'Title': f"You are a creative movie title generator. Generate 3-5 catchy, memorable movie titles based on this concept: '{user_prompt}'. Make them sound like blockbuster movies that would grab audience attention.",
            'Characters': f"You are a character development expert. Create 3-4 main characters for a movie based on this concept: '{user_prompt}'. Include their names, roles, personalities, backstories, and how they relate to each other. Make them three-dimensional and interesting.",
            'Tagline': f"You are a movie marketing expert. Create 3-5 powerful, memorable taglines for a movie based on this concept: '{user_prompt}'. Make them catchy, intriguing, and suitable for movie posters.",
            'Genre Bender': f"You are a creative genre-mixing expert. Take this concept: '{user_prompt}' and blend it with an unexpected genre twist. Explain how this genre combination would work, what elements from each genre you'd use, and why it would be compelling."
        }
        
        system_prompt = system_prompts.get(generation_type, system_prompts['Plot'])
        
        # Prepare request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': MODEL_NAME,
            'messages': [
                {
                    'role': 'system',
                    'content': system_prompt
                },
                {
                    'role': 'user',
                    'content': user_prompt
                }
            ],
            'max_tokens': 500,
            'temperature': 0.8,
            'top_p': 0.9
        }
        
        app.logger.info(f"Sending request to Together AI for {generation_type}")
        
        # Make API call to Together AI
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            generated_content = result['choices'][0]['message']['content']
            
            return jsonify({
                'success': True,
                'content': generated_content,
                'type': generation_type,
                'prompt': user_prompt
            })
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': f'AI service error: {response.status_code}',
                'details': 'Please try again later'
            }), 500
            
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Network error: {str(e)}")
        return jsonify({
            'error': 'Network error',
            'details': 'Unable to connect to AI service'
        }), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'details': 'Something went wrong processing your request'
        }), 500

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'FutureFlicks API'})

@app.route('/')
def serve_frontend():
    """Serve the frontend HTML file"""
    try:
        with open('index.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return "Frontend not found. Please ensure index.html exists.", 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
