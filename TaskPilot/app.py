import os
import logging
import json
from flask import Flask, render_template, request, jsonify, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "taskpilot-secret-key-2024")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, max_tokens=150):
    """Call Together AI API for productivity tips and suggestions"""
    if not TOGETHER_API_KEY:
        return "AI assistant is currently unavailable. Please configure your Together AI API key."
    
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {
                "role": "system",
                "content": "You are TaskPilot AI, a helpful productivity assistant. Provide concise, actionable advice for task management, time management, and productivity. Keep responses under 100 words and be encouraging."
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
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        result = response.json()
        
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content'].strip()
        else:
            return "I'm having trouble generating a response right now. Try again later!"
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return "AI assistant is temporarily unavailable. Please try again later."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return "Something went wrong. Please try again."

@app.route('/')
def index():
    """Serve the main TaskPilot interface"""
    return send_from_directory('templates', 'index.html')

@app.route('/ai-tip', methods=['POST'])
def ai_tip():
    """Get AI-powered productivity tips"""
    try:
        data = request.get_json()
        question = data.get('question', '')
        
        if not question:
            return jsonify({'error': 'No question provided'}), 400
        
        prompt = f"Give a practical productivity tip or time management strategy for: {question}"
        response = call_together_ai(prompt)
        
        return jsonify({'tip': response})
        
    except Exception as e:
        logging.error(f"Error in ai_tip endpoint: {e}")
        return jsonify({'error': 'Failed to get AI tip'}), 500

@app.route('/ai-prioritize', methods=['POST'])
def ai_prioritize():
    """Get AI suggestions for task prioritization"""
    try:
        data = request.get_json()
        tasks = data.get('tasks', [])
        
        if not tasks:
            return jsonify({'error': 'No tasks provided'}), 400
        
        task_list = "\n".join([f"- {task.get('text', '')}" for task in tasks])
        prompt = f"Help prioritize these tasks based on importance and urgency. Suggest which should be done first:\n{task_list}"
        
        response = call_together_ai(prompt, max_tokens=200)
        
        return jsonify({'suggestion': response})
        
    except Exception as e:
        logging.error(f"Error in ai_prioritize endpoint: {e}")
        return jsonify({'error': 'Failed to get prioritization suggestion'}), 500

@app.route('/ai-motivate', methods=['POST'])
def ai_motivate():
    """Get motivational quotes and encouragement"""
    try:
        data = request.get_json()
        context = data.get('context', 'general productivity')
        
        prompt = f"Provide a motivational quote or encouraging message related to {context}. Be inspiring and positive."
        response = call_together_ai(prompt, max_tokens=100)
        
        return jsonify({'message': response})
        
    except Exception as e:
        logging.error(f"Error in ai_motivate endpoint: {e}")
        return jsonify({'error': 'Failed to get motivation'}), 500

@app.route('/ai-estimate', methods=['POST'])
def ai_estimate():
    """Get AI-powered time estimates for tasks"""
    try:
        data = request.get_json()
        task_description = data.get('task', '')
        
        if not task_description:
            return jsonify({'error': 'No task description provided'}), 400
        
        prompt = f"Estimate how long this task might take to complete: '{task_description}'. Provide a realistic time range and brief explanation."
        response = call_together_ai(prompt, max_tokens=120)
        
        return jsonify({'estimate': response})
        
    except Exception as e:
        logging.error(f"Error in ai_estimate endpoint: {e}")
        return jsonify({'error': 'Failed to get time estimate'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
