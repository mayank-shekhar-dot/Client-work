import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Enable CORS for all routes
CORS(app)

# Initialize Together AI client
together_api_key = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
if together_api_key:
    together.api_key = together_api_key
else:
    logging.error("Together AI API key is missing!")

@app.route('/')
def index():
    """Serve the main HTML page"""
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_response():
    """Generate response using Together AI Mixtral model"""
    try:
        # Get prompt from request
        data = request.get_json()
        prompt = data.get("prompt", "").strip()

        if not prompt:
            return jsonify({'error': 'Empty or missing prompt'}), 400

        # Generate response using Together AI
        response = together.Complete.create(
            prompt=prompt,
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            max_tokens=512,
            temperature=0.7,
            top_p=0.8,
            repetition_penalty=1.1,
        )

        # Extract generated text
        generated_text = response['choices'][0]['text'].strip()

        return jsonify({
            'response': generated_text,
            'success': True
        })

    except together.error.AuthenticationError:
        app.logger.error("Together AI authentication failed")
        return jsonify({'error': 'Authentication failed. Please check your Together AI API key.'}), 401

    except together.error.RateLimitError:
        app.logger.error("Together AI rate limit exceeded")
        return jsonify({'error': 'Rate limit exceeded. Please try again later.'}), 429

    except Exception as e:
        app.logger.error(f"Error generating response: {str(e)}")
        return jsonify({'error': f'Failed to generate response: {str(e)}'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
