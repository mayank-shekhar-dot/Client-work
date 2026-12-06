import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
import requests
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "omniprompt-dev-key-2024")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Prompt modes configuration
PROMPT_MODES = {
    "generate": "Generate creative and detailed content based on the following prompt:",
    "explain": "Provide a clear and comprehensive explanation of the following topic:",
    "fix": "Analyze and fix any issues in the following content:",
    "rewrite": "Rewrite and improve the following content while maintaining its core meaning:",
    "summarize": "Create a concise and informative summary of the following content:",
    "plan": "Create a detailed plan or strategy for the following objective:",
    "expand": "Expand and elaborate on the following topic with additional details and insights:"
}

def count_tokens(text):
    """Simple token counter approximation"""
    return len(text.split())

def get_together_response(prompt, mode):
    """Send request to Together AI API"""
    try:
        system_prompt = PROMPT_MODES.get(mode, PROMPT_MODES["generate"])
        full_prompt = f"{system_prompt}\n\n{prompt}"
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": "You are OmniPrompt, a helpful AI assistant that provides detailed, accurate, and professional responses."},
                {"role": "user", "content": full_prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return f"⚠️ API Connection Error: Unable to connect to Together AI service. Please check your internet connection and try again."
    except KeyError as e:
        logging.error(f"Together AI API response format error: {e}")
        return f"⚠️ API Response Error: Unexpected response format from Together AI service."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"⚠️ System Error: An unexpected error occurred. Please try again later."

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/login', methods=['POST'])
def login():
    """Handle user login"""
    username = request.form.get('username', '').strip()
    if not username:
        username = "Guest"
    
    session['username'] = username
    session['prompt_history'] = []
    session['login_time'] = datetime.now().isoformat()
    
    return redirect('/')

@app.route('/logout')
def logout():
    """Handle user logout"""
    session.clear()
    return redirect('/')

@app.route('/process_prompt', methods=['POST'])
def process_prompt():
    """Process AI prompt request"""
    if 'username' not in session:
        return jsonify({'error': 'Please log in first'}), 401
    
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        mode = data.get('mode', 'generate')
        
        if not prompt:
            return jsonify({'error': 'Please enter a prompt'}), 400
        
        if mode not in PROMPT_MODES:
            return jsonify({'error': 'Invalid prompt mode'}), 400
        
        # Count tokens
        token_count = count_tokens(prompt)
        
        # Get AI response
        ai_response = get_together_response(prompt, mode)
        
        # Save to session history (keep last 5)
        if 'prompt_history' not in session:
            session['prompt_history'] = []
        
        prompt_entry = {
            'prompt': prompt,
            'mode': mode,
            'response': ai_response,
            'timestamp': datetime.now().isoformat(),
            'token_count': token_count
        }
        
        session['prompt_history'].append(prompt_entry)
        if len(session['prompt_history']) > 5:
            session['prompt_history'] = session['prompt_history'][-5:]
        
        session.modified = True
        
        return jsonify({
            'response': ai_response,
            'token_count': token_count,
            'mode': mode,
            'timestamp': prompt_entry['timestamp']
        })
        
    except Exception as e:
        logging.error(f"Error processing prompt: {e}")
        return jsonify({'error': 'An error occurred while processing your request'}), 500

@app.route('/get_history')
def get_history():
    """Get user's prompt history"""
    if 'username' not in session:
        return jsonify({'error': 'Please log in first'}), 401
    
    history = session.get('prompt_history', [])
    return jsonify({'history': history})

@app.route('/get_session_info')
def get_session_info():
    """Get current session information"""
    if 'username' not in session:
        return jsonify({'logged_in': False})
    
    return jsonify({
        'logged_in': True,
        'username': session['username'],
        'login_time': session.get('login_time', ''),
        'prompt_count': len(session.get('prompt_history', []))
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
