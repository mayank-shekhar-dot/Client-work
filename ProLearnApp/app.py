import os
import json
import logging
import random
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
import together  # Correct Together AI import

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_dev")
CORS(app)

# Set Together API key
together.api_key = os.environ.get(
    "TOGETHER_API_KEY",
    "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"
)

# In-memory storage for user progress and data
user_data = {}
quiz_templates = {
    "mathematics": [
        {"question": "What is 2 + 2?", "options": ["3", "4", "5", "6"], "correct": 1},
        {"question": "What is the square root of 16?", "options": ["2", "3", "4", "5"], "correct": 2},
        {"question": "What is 10 * 5?", "options": ["50", "45", "55", "40"], "correct": 0}
    ]
}

lessons_content = {
    "mathematics": {
        "title": "Introduction to Algebra",
        "content": "Algebra is a branch of mathematics dealing with symbols and the rules for manipulating those symbols.",
        "key_points": ["Variables represent unknown values", "Equations show relationships", "Solving means finding variable values"],
        "exercises": ["Solve: x + 5 = 12", "Simplify: 2x + 3x", "Factor: x² - 9"]
    }
}

def get_user_session():
    if 'user_id' not in session:
        session['user_id'] = f"user_{random.randint(1000, 9999)}"
    user_id = session['user_id']
    if user_id not in user_data:
        user_data[user_id] = {
            'level': 1,
            'xp': 0,
            'streak': 0,
            'badges': [],
            'completed_lessons': [],
            'quiz_scores': {},
            'study_notes': [],
            'last_active': datetime.now()
        }
    return user_data[user_id]

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat_with_ai():
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        user_session = get_user_session()

        prompt = f"You are an AI tutor. Student Level: {user_session['level']}\n\nUser: {user_message}\nAssistant:"
        response = together.Complete.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            prompt=prompt,
            max_tokens=500,
            temperature=0.7
        )
        ai_response = response['choices'][0]['text'].strip()

        user_session['xp'] += 5
        return jsonify({'response': ai_response, 'xp_gained': 5})

    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_quiz', methods=['POST'])
def generate_quiz():
    try:
        subject = request.json.get('subject', 'mathematics').lower()
        if subject in quiz_templates:
            questions = quiz_templates[subject]
        else:
            questions = quiz_templates['mathematics']
        return jsonify({'questions': questions, 'subject': subject})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/get_lesson', methods=['POST'])
def get_lesson():
    try:
        subject = request.json.get('subject', 'mathematics').lower()
        if subject in lessons_content:
            lesson = lessons_content[subject]
        else:
            lesson = lessons_content['mathematics']
        return jsonify({'lesson': lesson})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/debug_code', methods=['POST'])
def debug_code():
    """AI-powered code debugging assistance"""
    try:
        data = request.get_json()
        code = data.get('code', '')
        language = data.get('language', 'python')
        error_msg = data.get('error', '')

        prompt = f"You are an expert {language} developer. Review the following code and identify problems.\nError: {error_msg}\nCode:\n{code}\n\nSuggestions:"
        response = together.Complete.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            prompt=prompt,
            max_tokens=500,
            temperature=0.4
        )
        suggestions = response['choices'][0]['text'].strip()

        return jsonify({'suggestions': suggestions})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/user_progress', methods=['GET'])
def get_user_progress():
    try:
        return jsonify(get_user_session())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
