import os
import logging
import requests
import json
from datetime import datetime, date
from flask import Flask, render_template, request, jsonify, redirect, url_for

# Set up logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def generate_daily_quiz():
    """Generate a daily quiz using Together AI API"""
    try:
        # Create a unique seed based on today's date for consistent daily questions
        today = date.today().isoformat()
        
        prompt = f"""Generate a daily quiz with exactly 10 multiple choice questions for {today}. 
        Include questions from these categories: Science, History, Technology, Geography, and Fun Facts.
        
        Format the response as a JSON object with this exact structure:
        {{
            "date": "{today}",
            "questions": [
                {{
                    "id": 1,
                    "category": "Science",
                    "question": "What is the chemical symbol for gold?",
                    "options": ["Au", "Ag", "Go", "Gd"],
                    "correct": 0,
                    "explanation": "Au comes from the Latin word 'aurum' meaning gold."
                }}
            ]
        }}
        
        Make sure questions are engaging, educational, and of varying difficulty levels."""

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "meta-llama/Llama-2-7b-chat-hf",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            # Try to parse the JSON response
            try:
                quiz_data = json.loads(content)
                return quiz_data
            except json.JSONDecodeError:
                # Fallback to a default quiz if API response isn't valid JSON
                logging.warning("Failed to parse API response as JSON, using fallback quiz")
                return get_fallback_quiz()
        else:
            logging.error(f"Together AI API error: {response.status_code}")
            return get_fallback_quiz()
            
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        return get_fallback_quiz()

def get_fallback_quiz():
    """Fallback quiz in case API fails"""
    today = date.today().isoformat()
    return {
        "date": today,
        "questions": [
            {
                "id": 1,
                "category": "Science",
                "question": "What is the chemical symbol for water?",
                "options": ["H2O", "CO2", "NaCl", "O2"],
                "correct": 0,
                "explanation": "H2O represents two hydrogen atoms bonded to one oxygen atom."
            },
            {
                "id": 2,
                "category": "History",
                "question": "In which year did World War II end?",
                "options": ["1944", "1945", "1946", "1947"],
                "correct": 1,
                "explanation": "World War II ended in 1945 with the surrender of Japan."
            },
            {
                "id": 3,
                "category": "Technology",
                "question": "Who founded Microsoft?",
                "options": ["Steve Jobs", "Bill Gates", "Mark Zuckerberg", "Larry Page"],
                "correct": 1,
                "explanation": "Bill Gates co-founded Microsoft with Paul Allen in 1975."
            },
            {
                "id": 4,
                "category": "Geography",
                "question": "What is the capital of Australia?",
                "options": ["Sydney", "Melbourne", "Canberra", "Perth"],
                "correct": 2,
                "explanation": "Canberra is the capital city of Australia."
            },
            {
                "id": 5,
                "category": "Fun Facts",
                "question": "How many hearts does an octopus have?",
                "options": ["1", "2", "3", "4"],
                "correct": 2,
                "explanation": "An octopus has three hearts - two pump blood to the gills, one to the body."
            },
            {
                "id": 6,
                "category": "Science",
                "question": "What planet is known as the Red Planet?",
                "options": ["Venus", "Mars", "Jupiter", "Saturn"],
                "correct": 1,
                "explanation": "Mars is called the Red Planet due to iron oxide on its surface."
            },
            {
                "id": 7,
                "category": "History",
                "question": "Who painted the Mona Lisa?",
                "options": ["Vincent van Gogh", "Pablo Picasso", "Leonardo da Vinci", "Michelangelo"],
                "correct": 2,
                "explanation": "The Mona Lisa was painted by Leonardo da Vinci between 1503-1519."
            },
            {
                "id": 8,
                "category": "Technology",
                "question": "What does 'WWW' stand for?",
                "options": ["World Wide Web", "World Wide Width", "Web Wide World", "Wide World Web"],
                "correct": 0,
                "explanation": "WWW stands for World Wide Web, invented by Tim Berners-Lee."
            },
            {
                "id": 9,
                "category": "Geography",
                "question": "Which is the longest river in the world?",
                "options": ["Amazon", "Nile", "Mississippi", "Yangtze"],
                "correct": 1,
                "explanation": "The Nile River is the longest river in the world at 6,650 km."
            },
            {
                "id": 10,
                "category": "Fun Facts",
                "question": "What is the fastest land animal?",
                "options": ["Lion", "Cheetah", "Leopard", "Gazelle"],
                "correct": 1,
                "explanation": "The cheetah can reach speeds up to 70 mph (112 km/h)."
            }
        ]
    }

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/quiz')
def get_quiz():
    """API endpoint to get today's quiz"""
    quiz_data = generate_daily_quiz()
    return jsonify(quiz_data)

@app.route('/api/submit-score', methods=['POST'])
def submit_score():
    """API endpoint to submit quiz score"""
    try:
        data = request.json
        score = data.get('score', 0)
        total = data.get('total', 10)
        time_taken = data.get('time_taken', 0)
        
        # In a real application, you would save this to a database
        # For now, we'll just return success
        response = {
            'success': True,
            'score': score,
            'total': total,
            'percentage': round((score / total) * 100, 1),
            'time_taken': time_taken
        }
        
        return jsonify(response)
    except Exception as e:
        logging.error(f"Error submitting score: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to submit score'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
