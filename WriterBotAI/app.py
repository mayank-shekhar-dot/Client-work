import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json
from io import BytesIO
import tempfile

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_prompt="You are a helpful writing assistant.", max_tokens=2000):
    """Make a call to Together AI API"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if "choices" in result and len(result["choices"]) > 0:
            return result["choices"][0]["message"]["content"].strip()
        else:
            return "Error: No response from AI"
            
    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        return f"Error: API request failed - {str(e)}"
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_content():
    """Generate content based on user prompt and tone"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        tone = data.get('tone', 'professional').lower()
        
        if not prompt:
            return jsonify({"error": "Please provide a prompt"}), 400
        
        # Create system prompt based on tone
        tone_instructions = {
            'professional': "Write in a professional, formal tone suitable for business contexts.",
            'friendly': "Write in a friendly, conversational tone that's warm and approachable.",
            'humorous': "Write in a humorous, witty tone that's entertaining and engaging.",
            'casual': "Write in a casual, relaxed tone like you're talking to a friend.",
            'formal': "Write in a formal, academic tone with precise language.",
            'creative': "Write in a creative, imaginative tone with vivid descriptions."
        }
        
        system_prompt = f"You are a skilled writing assistant. {tone_instructions.get(tone, tone_instructions['professional'])} Generate high-quality content based on the user's request."
        
        content = call_together_ai(prompt, system_prompt)
        
        return jsonify({"content": content})
        
    except Exception as e:
        logging.error(f"Error in generate_content: {e}")
        return jsonify({"error": f"Failed to generate content: {str(e)}"}), 500

@app.route('/rewrite', methods=['POST'])
def rewrite_text():
    """Rewrite selected text"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({"error": "Please provide text to rewrite"}), 400
        
        prompt = f"Rewrite the following text to make it clearer and more engaging while maintaining the same meaning:\n\n{text}"
        system_prompt = "You are a skilled editor. Rewrite the given text to improve clarity, flow, and engagement while preserving the original meaning."
        
        rewritten = call_together_ai(prompt, system_prompt)
        
        return jsonify({"rewritten": rewritten})
        
    except Exception as e:
        logging.error(f"Error in rewrite_text: {e}")
        return jsonify({"error": f"Failed to rewrite text: {str(e)}"}), 500

@app.route('/expand', methods=['POST'])
def expand_text():
    """Expand selected text into more detailed paragraphs"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({"error": "Please provide text to expand"}), 400
        
        prompt = f"Expand the following text into more detailed paragraphs with additional context, examples, and elaboration:\n\n{text}"
        system_prompt = "You are a skilled writer. Expand the given text by adding relevant details, examples, and context to create comprehensive paragraphs."
        
        expanded = call_together_ai(prompt, system_prompt)
        
        return jsonify({"expanded": expanded})
        
    except Exception as e:
        logging.error(f"Error in expand_text: {e}")
        return jsonify({"error": f"Failed to expand text: {str(e)}"}), 500

@app.route('/fix-grammar', methods=['POST'])
def fix_grammar():
    """Fix grammar and suggest improvements"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({"error": "Please provide text to check"}), 400
        
        prompt = f"Check the following text for grammar errors, spelling mistakes, and clarity issues. Provide the corrected version:\n\n{text}"
        system_prompt = "You are a professional editor and grammar checker. Fix grammar, spelling, and clarity issues in the given text. Provide only the corrected version."
        
        corrected = call_together_ai(prompt, system_prompt)
        
        return jsonify({"corrected": corrected})
        
    except Exception as e:
        logging.error(f"Error in fix_grammar: {e}")
        return jsonify({"error": f"Failed to fix grammar: {str(e)}"}), 500

@app.route('/generate-title', methods=['POST'])
def generate_title():
    """Generate a title based on content"""
    try:
        data = request.get_json()
        content = data.get('content', '').strip()
        
        if not content:
            return jsonify({"error": "Please provide content to generate a title for"}), 400
        
        prompt = f"Generate 3 compelling titles for the following content. Make them engaging and relevant:\n\n{content}"
        system_prompt = "You are a skilled copywriter. Generate catchy, relevant titles that capture the essence of the content."
        
        titles = call_together_ai(prompt, system_prompt)
        
        return jsonify({"titles": titles})
        
    except Exception as e:
        logging.error(f"Error in generate_title: {e}")
        return jsonify({"error": f"Failed to generate title: {str(e)}"}), 500

@app.route('/export', methods=['POST'])
def export_text():
    """Export text as a downloadable file"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        filename = data.get('filename', 'writing_assistant_export.txt')
        
        if not text:
            return jsonify({"error": "No text to export"}), 400
        
        # Create a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(text)
            temp_path = f.name
        
        # Send file and clean up
        def remove_file(response):
            try:
                os.unlink(temp_path)
            except Exception:
                pass
            return response
        
        return send_file(temp_path, as_attachment=True, download_name=filename, mimetype='text/plain')
        
    except Exception as e:
        logging.error(f"Error in export_text: {e}")
        return jsonify({"error": f"Failed to export text: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
