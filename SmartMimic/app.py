import os
import logging
import tempfile
from flask import Flask, request, jsonify, send_from_directory, send_file
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_cors import CORS
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
CORS(app)

# Set Together AI key
together.api_key = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")

# Preset famous writing styles
FAMOUS_STYLES = {
    "shakespeare": {
        "name": "Shakespeare",
        "sample": "To be, or not to be, that is the question: Whether 'tis nobler in the mind to suffer..."
    },
    "elon_musk": {
        "name": "Elon Musk Tweet",
        "sample": "Mars needs memes. Also, we're making great progress on sustainable transport. 🚀"
    },
    "steve_jobs": {
        "name": "Steve Jobs Speech",
        "sample": "Innovation distinguishes between a leader and a follower. We are here to make great products."
    },
    "hemingway": {
        "name": "Ernest Hemingway",
        "sample": "The sun rose slowly over the mountains. It was a good day for fishing."
    },
    "business_email": {
        "name": "Professional Email",
        "sample": "Dear Team, I hope this email finds you well. Please let me know if you have any questions."
    }
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_text():
    try:
        data = request.json
        sample_text = data.get('sample_text', '').strip()
        topic = data.get('topic', '').strip()
        style_tone = data.get('style_tone', 'neutral')

        if not sample_text:
            return jsonify({'error': 'Sample text is required'}), 400
        if not topic:
            return jsonify({'error': 'Topic is required'}), 400

        # Create prompt for Together AI
        prompt = f"""Given this writing style sample:
\"\"\"
{sample_text}
\"\"\"

Write about the following topic using the same style, tone, and structure as the sample above:
Topic: {topic}

Additional style guidance: {style_tone}

Generate content that matches the writing style, tone, sentence structure, and overall feel of the sample provided."""

        response = together.Complete.create(
            prompt=prompt,
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            max_tokens=500,
            temperature=0.7,
            top_p=0.7,
            repetition_penalty=1.1,
        )

        generated_text = response['choices'][0]['text'].strip()

        return jsonify({
            'success': True,
            'generated_text': generated_text
        })

    except Exception as e:
        logging.error(f"Error generating text: {str(e)}")
        return jsonify({'error': f'Failed to generate text: {str(e)}'}), 500

@app.route('/export', methods=['POST'])
def export_text():
    try:
        data = request.json
        text = data.get('text', '').strip()

        if not text:
            return jsonify({'error': 'No text to export'}), 400

        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
        temp_file.write(text)
        temp_file.close()

        return send_file(
            temp_file.name,
            as_attachment=True,
            download_name='mimicked_text.txt',
            mimetype='text/plain'
        )

    except Exception as e:
        logging.error(f"Error exporting text: {str(e)}")
        return jsonify({'error': f'Failed to export text: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
