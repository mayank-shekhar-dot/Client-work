import os
import json
import logging
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "brainboost-secret-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, max_tokens=500):
    """Make API call to Together AI"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return f"Error: API returned status {response.status_code}"
    except Exception as e:
        logging.error(f"Together AI API exception: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    """Generate flashcards from text using AI"""
    data = request.json
    text = data.get('text', '')
    
    prompt = f"""
    Convert the following text into flashcards. Create 5-10 question-answer pairs.
    Format as JSON array with objects containing 'question' and 'answer' fields.
    
    Text: {text}
    
    Return only the JSON array, no other text.
    """
    
    result = call_together_ai(prompt, max_tokens=800)
    
    try:
        # Try to parse as JSON
        flashcards = json.loads(result)
        return jsonify({"flashcards": flashcards})
    except:
        # If JSON parsing fails, create a simple format
        return jsonify({
            "flashcards": [
                {"question": "Generated content", "answer": result}
            ]
        })

@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """Generate quiz questions from topic using AI"""
    data = request.json
    topic = data.get('topic', '')
    question_type = data.get('type', 'mcq')
    count = data.get('count', 5)
    
    if question_type == 'mcq':
        prompt = f"""
        Create {count} multiple choice questions about {topic}.
        Format as JSON array with objects containing:
        - question: the question text
        - options: array of 4 possible answers
        - correct: index of correct answer (0-3)
        
        Return only the JSON array.
        """
    elif question_type == 'truefalse':
        prompt = f"""
        Create {count} true/false questions about {topic}.
        Format as JSON array with objects containing:
        - question: the question text
        - correct: true or false
        
        Return only the JSON array.
        """
    else:  # fill in blanks
        prompt = f"""
        Create {count} fill-in-the-blank questions about {topic}.
        Format as JSON array with objects containing:
        - question: the question with _____ for blanks
        - answer: the correct word/phrase to fill the blank
        
        Return only the JSON array.
        """
    
    result = call_together_ai(prompt, max_tokens=1000)
    
    try:
        questions = json.loads(result)
        return jsonify({"questions": questions})
    except:
        # Fallback format
        return jsonify({
            "questions": [
                {"question": f"Question about {topic}", "answer": result}
            ]
        })

@app.route('/api/summarize', methods=['POST'])
def summarize_text():
    """Summarize text using AI"""
    data = request.json
    text = data.get('text', '')
    
    prompt = f"""
    Summarize the following text in 2-3 concise sentences:
    
    {text}
    """
    
    result = call_together_ai(prompt, max_tokens=300)
    return jsonify({"summary": result})

@app.route('/api/eli5', methods=['POST'])
def explain_like_five():
    """Simplify complex text for easy understanding"""
    data = request.json
    text = data.get('text', '')
    
    prompt = f"""
    Explain this complex text in very simple terms that a 5-year-old could understand:
    
    {text}
    
    Use simple words, short sentences, and relatable examples.
    """
    
    result = call_together_ai(prompt, max_tokens=400)
    return jsonify({"explanation": result})

@app.route('/api/memory-tricks', methods=['POST'])
def memory_tricks():
    """Generate memory tricks and mnemonics"""
    data = request.json
    text = data.get('text', '')
    
    prompt = f"""
    Suggest 3-5 memory tricks, mnemonics, or techniques to help remember this information:
    
    {text}
    
    Include acronyms, visual associations, chunking methods, or rhymes.
    """
    
    result = call_together_ai(prompt, max_tokens=500)
    return jsonify({"tricks": result})

@app.route('/api/study-plan', methods=['POST'])
def generate_study_plan():
    """Generate AI study plan"""
    data = request.json
    topic = data.get('topic', '')
    duration = data.get('duration', '1 week')
    
    prompt = f"""
    Create a detailed study plan for learning {topic} over {duration}.
    Include daily goals, key concepts to focus on, and recommended activities.
    Format as a structured plan with clear daily breakdown.
    """
    
    result = call_together_ai(prompt, max_tokens=600)
    return jsonify({"plan": result})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
