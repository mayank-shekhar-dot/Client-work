import os
import logging
import requests
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dreamvibe-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def generate_content(prompt, content_type):
    """Generate content using Together AI API"""
    
    # Modify prompt based on content type
    if content_type == "story":
        system_prompt = "You are a creative writer specializing in poetic dream stories. Write a beautiful, surreal narrative story based on the dream description provided."
        user_prompt = f"Write a poetic dream story about: {prompt}"
    elif content_type == "art":
        system_prompt = "You are a visual artist who creates detailed descriptions of surreal artwork. Describe visual art in vivid, imaginative detail."
        user_prompt = f"Describe a surreal visual artwork based on the dream: {prompt}"
    elif content_type == "music":
        system_prompt = "You are a musician and lyricist who creates atmospheric music descriptions and lyrics. Focus on mood, instruments, and lyrical content."
        user_prompt = f"Write lyrics or describe a music scene inspired by the dream: {prompt}"
    else:
        system_prompt = "You are a creative AI assistant."
        user_prompt = prompt
    
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 1000,
        "temperature": 0.8,
        "top_p": 0.9
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, json=data, headers=headers, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if "choices" in result and len(result["choices"]) > 0:
            return result["choices"][0]["message"]["content"].strip()
        else:
            return "Unable to generate content. Please try again."
            
    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        return f"Error generating content: {str(e)}"
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"Unexpected error: {str(e)}"

@app.route('/')
def index():
    """Serve the main page"""
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_dreamvibe():
    """Generate DreamVibe content based on user input"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        content_types = data.get('content_types', [])
        
        if not prompt:
            return jsonify({'error': 'Please provide a dream description'}), 400
        
        if not content_types:
            return jsonify({'error': 'Please select at least one content type'}), 400
        
        results = {}
        
        # Generate content for each requested type
        for content_type in content_types:
            if content_type in ['story', 'art', 'music']:
                logging.info(f"Generating {content_type} for prompt: {prompt[:50]}...")
                content = generate_content(prompt, content_type)
                results[content_type] = content
        
        return jsonify({'results': results})
        
    except Exception as e:
        logging.error(f"Error in generate_dreamvibe: {e}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'DreamVibe API'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
