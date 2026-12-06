import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "askomatic-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def detect_subject(question):
    """Detect the subject/category of the question"""
    question_lower = question.lower()
    
    # Define patterns for different subjects
    subjects = {
        "Math": ["calculate", "solve", "equation", "formula", "integral", "derivative", "algebra", "geometry", "statistics", "probability"],
        "Code": ["python", "javascript", "function", "algorithm", "debug", "program", "coding", "software", "html", "css", "sql"],
        "Science": ["physics", "chemistry", "biology", "experiment", "theory", "atom", "molecule", "evolution", "genetics"],
        "History": ["when", "who", "what happened", "war", "ancient", "century", "historical", "timeline", "civilization"],
        "Literature": ["book", "author", "poem", "novel", "story", "character", "plot", "theme", "analysis"],
        "Geography": ["country", "capital", "continent", "ocean", "mountain", "river", "climate", "population"],
        "General": []
    }
    
    for subject, keywords in subjects.items():
        if any(keyword in question_lower for keyword in keywords):
            return subject
    
    return "General"

def call_together_ai(prompt, system_prompt="You are a helpful AI assistant."):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "meta-llama/Llama-3-8b-chat-hf",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return f"Error: Unable to get response from AI service. Status: {response.status_code}"
            
    except Exception as e:
        logging.error(f"Exception in Together AI call: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')


@app.route('/api/ask', methods=['POST'])
def ask_question():
    """Handle question asking"""
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        
        if not question:
            return jsonify({"error": "Question is required"}), 400
        
        # Detect subject
        subject = detect_subject(question)
        
        # Get AI response
        answer = call_together_ai(question)
        
        return jsonify({
            "question": question,
            "answer": answer,
            "subject": subject
        })
        
    except Exception as e:
        logging.error(f"Error in ask_question: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/simplify', methods=['POST'])
def simplify_answer():
    """Simplify answer in ELI5 style"""
    try:
        data = request.get_json()
        original_answer = data.get('answer', '')
        question = data.get('question', '')
        
        if not original_answer:
            return jsonify({"error": "Answer is required"}), 400
        
        prompt = f"Explain this answer in simple terms that a 5-year-old could understand:\n\nOriginal Question: {question}\nOriginal Answer: {original_answer}"
        simplified = call_together_ai(prompt, "You are an expert at explaining complex topics in very simple terms for children.")
        
        return jsonify({"simplified_answer": simplified})
        
    except Exception as e:
        logging.error(f"Error in simplify_answer: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/example', methods=['POST'])
def add_example():
    """Add example to answer"""
    try:
        data = request.get_json()
        original_answer = data.get('answer', '')
        question = data.get('question', '')
        
        if not original_answer:
            return jsonify({"error": "Answer is required"}), 400
        
        prompt = f"Add a practical example to this answer:\n\nQuestion: {question}\nAnswer: {original_answer}\n\nPlease provide the original answer followed by a clear, practical example."
        answer_with_example = call_together_ai(prompt, "You are an expert at providing clear, practical examples to help people understand concepts better.")
        
        return jsonify({"answer_with_example": answer_with_example})
        
    except Exception as e:
        logging.error(f"Error in add_example: {str(e)}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
