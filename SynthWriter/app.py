import os
import json
import re
import logging
from flask import Flask, request, jsonify, send_from_directory, make_response
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def clean_and_parse_json(content):
    """Safely extract and parse JSON from Together AI response"""
    try:
        # Remove bad control characters
        content = content.replace('\r', '').replace('\t', ' ').replace('\n', ' ')
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if not match:
            raise ValueError("No valid JSON object found in content.")
        json_str = match.group()
        return json.loads(json_str)
    except Exception as e:
        raise ValueError(f"Failed to parse JSON: {e}")

def call_together_api(prompt, max_tokens=2000):
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
        "messages": [
            {
                "role": "system",
                "content": "You are SynthWriter, an expert writing assistant. Always respond with valid JSON in the exact format requested."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }

    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]
        return clean_and_parse_json(content)

    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        raise Exception(f"API request failed: {str(e)}")
    except Exception as e:
        logging.error(f"Error processing API response: {e}")
        raise Exception(f"Error processing response: {str(e)}")

@app.route('/')
def serve_ui():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_content():
    try:
        data = request.get_json()

        topic = data.get('topic', '').strip()
        writing_type = data.get('writing_type', 'Blog')
        tone = data.get('tone', 'Casual')
        length = data.get('length', 'Medium')
        keywords = data.get('keywords', '').strip()

        if not topic:
            return jsonify({'error': 'Topic is required'}), 400

        prompt = f"""You are SynthWriter, an expert writing assistant.

Write a {tone.lower()} {writing_type.lower()} titled "{topic}" in {length.lower()} format.
"""
        if keywords:
            prompt += f"Include these keywords naturally: {keywords}\n"

        prompt += """
Return only JSON in this exact format:
{
  "title": "...",
  "content": "...",
  "summary": "..."
}
"""

        result = call_together_api(prompt)
        return jsonify(result)

    except Exception as e:
        logging.error(f"Error generating content: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/rewrite', methods=['POST'])
def rewrite_content():
    try:
        data = request.get_json()

        content = data.get('content', '').strip()
        tone = data.get('tone', 'Casual')

        if not content:
            return jsonify({'error': 'Content is required'}), 400

        prompt = f"""You are SynthWriter, an expert writing assistant.

Rewrite the following content in a {tone.lower()} tone while maintaining the core message and structure:

\"\"\"{content}\"\"\"

Return only JSON in this exact format:
{{
  "title": "Rewritten Content",
  "content": "...",
  "summary": "..."
}}
"""

        result = call_together_api(prompt)
        return jsonify(result)

    except Exception as e:
        logging.error(f"Error rewriting content: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/summarize', methods=['POST'])
def summarize_content():
    try:
        data = request.get_json()

        content = data.get('content', '').strip()
        if not content:
            return jsonify({'error': 'Content is required'}), 400

        prompt = f"""You are SynthWriter, an expert writing assistant.

Summarize the following content in a concise and clear manner:

\"\"\"{content}\"\"\"

Return only JSON in this exact format:
{{
  "title": "Content Summary",
  "content": "...",
  "summary": "..."
}}
"""

        result = call_together_api(prompt, max_tokens=1000)
        return jsonify(result)

    except Exception as e:
        logging.error(f"Error summarizing content: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/export', methods=['POST'])
def export_content():
    try:
        data = request.get_json()

        title = data.get('title', 'Generated Content')
        content = data.get('content', '')
        summary = data.get('summary', '')

        if not content:
            return jsonify({'error': 'No content to export'}), 400

        export_text = f"Title: {title}\n\nContent:\n{content}\n\n"
        if summary:
            export_text += f"Summary:\n{summary}"

        response = make_response(export_text)
        response.headers['Content-Type'] = 'text/plain'
        response.headers['Content-Disposition'] = f'attachment; filename=\"{title.replace(' ', '_')}.txt\"'

        return response

    except Exception as e:
        logging.error(f"Error exporting content: {e}")
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
