import os
import json
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key_123")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai-assistant', methods=['POST'])
def ai_assistant():
    """Handle AI assistant requests using Together AI API"""
    try:
        data = request.get_json()
        user_input = data.get('message', '')
        context = data.get('context', 'general')
        
        if not user_input:
            return jsonify({'error': 'No message provided'}), 400
        
        # Prepare the prompt based on context
        if context == 'flashcards':
            prompt = f"Generate 5 educational flashcards based on this topic: {user_input}. Format as JSON array with 'question' and 'answer' fields."
        elif context == 'summary':
            prompt = f"Create a concise study summary for: {user_input}. Include key points and main concepts."
        elif context == 'study_tips':
            prompt = f"Provide specific study tips and strategies for: {user_input}. Focus on effective learning techniques."
        else:
            prompt = f"As a helpful study assistant, answer this student question: {user_input}"
        
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': 'mistralai/Mixtral-8x7B-Instruct-v0.1',
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are a helpful AI study assistant for students. Provide clear, educational, and encouraging responses.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code == 200:
            ai_response = response.json()
            message = ai_response['choices'][0]['message']['content']
            return jsonify({'response': message})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'AI service temporarily unavailable'}), 503
            
    except Exception as e:
        logging.error(f"AI Assistant error: {str(e)}")
        return jsonify({'error': 'Failed to process AI request'}), 500

@app.route('/api/export-data', methods=['GET'])
def export_data():
    """Export user data as JSON"""
    try:
        # In a real app, this would fetch from database
        # For now, return a template for client-side data export
        return jsonify({
            'success': True,
            'message': 'Data export initiated'
        })
    except Exception as e:
        logging.error(f"Export error: {str(e)}")
        return jsonify({'error': 'Failed to export data'}), 500

@app.route('/api/motivational-quote', methods=['GET'])
def get_motivational_quote():
    """Get a random motivational quote for students"""
    quotes = [
        "Success is the sum of small efforts repeated day in and day out. - Robert Collier",
        "The expert in anything was once a beginner. - Helen Hayes",
        "Education is the most powerful weapon which you can use to change the world. - Nelson Mandela",
        "The only way to do great work is to love what you do. - Steve Jobs",
        "Learning never exhausts the mind. - Leonardo da Vinci",
        "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
        "Success is not final, failure is not fatal: it is the courage to continue that counts. - Winston Churchill",
        "The more that you read, the more things you will know. The more that you learn, the more places you'll go. - Dr. Seuss",
        "Believe you can and you're halfway there. - Theodore Roosevelt",
        "Don't watch the clock; do what it does. Keep going. - Sam Levenson"
    ]
    
    import random
    quote = random.choice(quotes)
    return jsonify({'quote': quote})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
