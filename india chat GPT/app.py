import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# In-memory storage for chat history (simple implementation)
@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages and return AI response"""
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({'error': 'Message is required'}), 400
        
        user_message = data['message'].strip()
        
        if not user_message:
            return jsonify({'error': 'Message cannot be empty'}), 400
        
        # Add user message to history
        chat_history.append({
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Prepare messages for Together AI API
        messages = [
            {
                "role": "system",
                "content": "You are a helpful AI assistant. Provide clear, concise, and helpful responses to user queries."
            }
        ]
        
        # Add recent chat history (last 10 messages to avoid token limits)
        recent_history = chat_history[-10:]
        for msg in recent_history:
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })
        
        # Make API call to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        app.logger.debug(f"Making API call to Together AI with payload: {payload}")
        
        response = requests.post(
            TOGETHER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'error': f'AI service error: {response.status_code}. Please try again.'
            }), 500
        
        response_data = response.json()
        
        if 'choices' not in response_data or not response_data['choices']:
            app.logger.error(f"Invalid response from Together AI: {response_data}")
            return jsonify({'error': 'Invalid response from AI service'}), 500
        
        ai_message = response_data['choices'][0]['message']['content']
        
        # Add AI response to history
        chat_history.append({
            'role': 'assistant',
            'content': ai_message,
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({
            'message': ai_message,
            'timestamp': datetime.now().isoformat()
        })
        
    except requests.exceptions.Timeout:
        app.logger.error("Request to Together AI timed out")
        return jsonify({'error': 'Request timed out. Please try again.'}), 504
    
    except requests.exceptions.ConnectionError:
        app.logger.error("Connection error to Together AI")
        return jsonify({'error': 'Connection error. Please check your internet connection.'}), 503
    
    except Exception as e:
        app.logger.error(f"Unexpected error in chat endpoint: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

@app.route('/clear', methods=['POST'])
def clear_chat():
    """Clear chat history"""
    global chat_history
    chat_history = []
    return jsonify({'success': True})

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
