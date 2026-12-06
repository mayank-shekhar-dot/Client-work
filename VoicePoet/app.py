import os
import json
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key")
CORS(app)

# Initialize Together AI client
together_api_key = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
together_client = together.Together(api_key=together_api_key)

@app.route('/')
def serve_ui():
    return send_from_directory('templates', 'index.html')


@app.route('/generate-poem', methods=['POST'])
def generate_poem():
    """Generate a poem using Together AI"""
    try:
        data = request.get_json()
        
        # Extract parameters from request
        topic = data.get('topic', '').strip()
        style = data.get('style', 'Free Verse')
        tone = data.get('tone', 'Hopeful')
        language = data.get('language', 'English')
        
        if not topic:
            return jsonify({'error': 'Topic is required'}), 400
        
        # Construct prompt for Together AI
        prompt = f"""You are VoicePoet, an expert poetry generator.

Write a poem in the style of {style}, with a {tone} tone, on the topic "{topic}".
Keep it under 150 words and beautiful.
Write the poem in {language}.

Return only JSON in this format:
{{
  "title": "...",
  "poem": "..."
}}"""
        
        # Make API call to Together AI
        response = together_client.chat.completions.create(
            model="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7
        )
        
        # Extract response content
        response_text = response.choices[0].message.content.strip()
        
        # Try to parse JSON response
        try:
            poem_data = json.loads(response_text)
            return jsonify(poem_data)
        except json.JSONDecodeError:
            # If JSON parsing fails, try to extract title and poem manually
            lines = response_text.split('\n')
            title = "Untitled Poem"
            poem = response_text
            
            # Try to find a title in the first few lines
            for line in lines[:3]:
                if line.strip() and not line.startswith('{') and not line.startswith('"'):
                    title = line.strip()
                    poem = '\n'.join(lines[1:]).strip()
                    break
            
            return jsonify({
                'title': title,
                'poem': poem
            })
    
    except Exception as e:
        logging.error(f"Error generating poem: {str(e)}")
        return jsonify({'error': f'Failed to generate poem: {str(e)}'}), 500

@app.route('/rewrite-poem', methods=['POST'])
def rewrite_poem():
    """Rewrite an existing poem in a different tone"""
    try:
        data = request.get_json()
        
        # Extract parameters from request
        original_poem = data.get('poem', '').strip()
        new_tone = data.get('tone', 'Hopeful')
        style = data.get('style', 'Free Verse')
        language = data.get('language', 'English')
        
        if not original_poem:
            return jsonify({'error': 'Original poem is required'}), 400
        
        # Construct prompt for rewriting
        prompt = f"""You are VoicePoet, an expert poetry generator.

Rewrite the following poem in a {new_tone} tone, maintaining the same style ({style}) and theme.
Keep it under 150 words and beautiful.
Write the poem in {language}.

Original poem:
{original_poem}

Return only JSON in this format:
{{
  "title": "...",
  "poem": "..."
}}"""
        
        # Make API call to Together AI
        response = together_client.chat.completions.create(
            model="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7
        )
        
        # Extract response content
        response_text = response.choices[0].message.content.strip()
        
        # Try to parse JSON response
        try:
            poem_data = json.loads(response_text)
            return jsonify(poem_data)
        except json.JSONDecodeError:
            # If JSON parsing fails, try to extract title and poem manually
            lines = response_text.split('\n')
            title = "Rewritten Poem"
            poem = response_text
            
            # Try to find a title in the first few lines
            for line in lines[:3]:
                if line.strip() and not line.startswith('{') and not line.startswith('"'):
                    title = line.strip()
                    poem = '\n'.join(lines[1:]).strip()
                    break
            
            return jsonify({
                'title': title,
                'poem': poem
            })
    
    except Exception as e:
        logging.error(f"Error rewriting poem: {str(e)}")
        return jsonify({'error': f'Failed to rewrite poem: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
