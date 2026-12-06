import os
import logging
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS


# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__, template_folder='.')
app.secret_key = os.environ.get("SESSION_SECRET", "qwikgen-secret-key-2025")
CORS(app)

# API Keys (placeholders - to be configured with real APIs later)
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "placeholder-together-api-key")
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "placeholder-stability-api-key")

# AI Models configuration
AI_MODELS = {
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf",
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1"
}

# Main Routes
@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route("/")
def home():
    return render_template("privacy-Policy.html")

@app.route('/disclaimer')
def disclaimer():
    """Serve the disclaimer page"""
    return render_template('disclaimer.html')

@app.route('/about-us')
def about_us():
    """Serve the about us page"""
    return render_template('about-us.html')

@app.route('/terms-and-conditions')
def terms_conditions():
    """Serve the terms and conditions page"""
    return render_template('terms-and-conditions.html')

@app.route('/contact-us')
def contact_us():
    """Serve the contact us page"""
    return render_template('contact-us.html')

# API Endpoints for AI Features
@app.route('/api/generate-text', methods=['POST'])
def generate_text():
    """Generate text using AI - Text Generator feature"""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        tool_type = data.get('type', 'general')
        
        # Mock response for now - to be replaced with real AI API
        if tool_type == 'blog':
            response_text = f"Generated blog content for: {prompt[:100]}..."
        elif tool_type == 'email':
            response_text = f"Generated professional email for: {prompt[:100]}..."
        elif tool_type == 'startup':
            response_text = f"Startup idea generated for: {prompt[:100]}..."
        else:
            response_text = f"Generated text for: {prompt[:100]}..."
        
        return jsonify({
            'success': True,
            'content': response_text,
            'type': tool_type
        })
    except Exception as e:
        logging.error(f"Text generation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-code', methods=['POST'])
def generate_code():
    """Generate code - Code Writing feature"""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        language = data.get('language', 'python')
        
        # Mock code generation
        code_template = f"""
# Generated {language} code for: {prompt}
def main():
    print("Hello, World!")
    # Your {language} code here
    return "Generated code"

if __name__ == "__main__":
    main()
"""
        
        return jsonify({
            'success': True,
            'code': code_template,
            'language': language
        })
    except Exception as e:
        logging.error(f"Code generation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    """AI Chatbot feature"""
    try:
        data = request.json
        message = data.get('message', '')
        
        # Mock chat response
        response_text = f"AI Response: Thank you for your message '{message}'. This is a placeholder response from the AI chatbot."
        
        return jsonify({
            'success': True,
            'response': response_text
        })
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/summarize', methods=['POST'])
def summarize_text():
    """Text Summarizer feature"""
    try:
        data = request.json
        text = data.get('text', '')
        
        # Mock summarization
        summary = f"Summary: This is a mock summarization of your text ({len(text)} characters). Key points extracted and condensed."
        
        return jsonify({
            'success': True,
            'summary': summary
        })
    except Exception as e:
        logging.error(f"Summarization error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/translate', methods=['POST'])
def translate_text():
    """Translator feature"""
    try:
        data = request.json
        text = data.get('text', '')
        target_lang = data.get('target_language', 'english')
        
        # Mock translation
        translation = f"Translated to {target_lang}: {text} (This is a mock translation)"
        
        return jsonify({
            'success': True,
            'translation': translation,
            'target_language': target_lang
        })
    except Exception as e:
        logging.error(f"Translation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/homework-help', methods=['POST'])
def homework_help():
    """Homework Helper feature"""
    try:
        data = request.json
        question = data.get('question', '')
        subject = data.get('subject', 'general')
        
        # Mock homework help
        answer = f"Homework help for {subject}: {question} - This is a detailed explanation (mock response)."
        
        return jsonify({
            'success': True,
            'answer': answer,
            'subject': subject
        })
    except Exception as e:
        logging.error(f"Homework help error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/explain-simple', methods=['POST'])
def explain_simple():
    """Explain Like I'm 5 feature"""
    try:
        data = request.json
        topic = data.get('topic', '')
        
        # Mock simple explanation
        explanation = f"Simple explanation: {topic} is like... (This is a mock simple explanation for children)"
        
        return jsonify({
            'success': True,
            'explanation': explanation
        })
    except Exception as e:
        logging.error(f"Simple explanation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    """Image Generation feature"""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        style = data.get('style', 'realistic')
        
        # Mock image generation response
        return jsonify({
            'success': True,
            'image_url': f"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'><rect width='400' height='300' fill='%23f0f0f0'/><text x='200' y='150' text-anchor='middle' font-family='Arial' font-size='16'>Generated Image: {prompt}</text></svg>",
            'prompt': prompt,
            'style': style
        })
    except Exception as e:
        logging.error(f"Image generation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/contact', methods=['POST'])
def submit_contact():
    """Handle contact form submissions"""
    try:
        data = request.json
        name = data.get('name', '')
        email = data.get('email', '')
        message = data.get('message', '')
        
        # Log the contact form submission
        logging.info(f"Contact form submission: {name} ({email})")
        
        return jsonify({
            'success': True,
            'message': 'Thank you for your message! We will get back to you soon.'
        })
    except Exception as e:
        logging.error(f"Contact form error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return render_template('index.html'), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)