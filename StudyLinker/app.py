import os
import logging
from flask import Flask, render_template_string, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "studylinker-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, max_tokens=500):
    """Call Together AI API with the given prompt"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content'].strip()
        else:
            return f"Error: API returned status {response.status_code}"
    except Exception as e:
        return f"Error calling AI API: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai-search', methods=['POST'])
def ai_search():
    """AI-powered search assistant"""
    data = request.get_json()
    query = data.get('query', '')
    
    if not query:
        return jsonify({'error': 'No query provided'}), 400
    
    prompt = f"""You are a helpful study assistant. Answer this student's question clearly and concisely: {query}

Provide a helpful answer and suggest 2-3 relevant study resources or topics they should explore."""
    
    response = call_together_ai(prompt)
    return jsonify({'response': response})

@app.route('/api/generate-links', methods=['POST'])
def generate_links():
    """Auto-link generator for study topics"""
    data = request.get_json()
    topic = data.get('topic', '')
    
    if not topic:
        return jsonify({'error': 'No topic provided'}), 400
    
    prompt = f"""For the study topic "{topic}", suggest 3 high-quality learning resources in this format:
1. YouTube: [Channel Name] - [Video Title]
2. Website: [Website Name] - [Page Description]
3. Additional: [Resource Type] - [Description]

Focus on reputable educational sources."""
    
    response = call_together_ai(prompt)
    return jsonify({'links': response})

@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """Smart quiz generator based on content"""
    data = request.get_json()
    content = data.get('content', '')
    topic = data.get('topic', '')
    
    if not content and not topic:
        return jsonify({'error': 'No content or topic provided'}), 400
    
    base_content = content if content else topic
    prompt = f"""Create 5 multiple choice questions based on this content: {base_content}

Format each question as:
Q1: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Correct: [Letter]

Make the questions test understanding, not just memorization."""
    
    response = call_together_ai(prompt, max_tokens=800)
    return jsonify({'quiz': response})

@app.route('/api/simplify-concept', methods=['POST'])
def simplify_concept():
    """Concept simplifier for complex topics"""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    prompt = f"""Simplify this complex text for easier understanding. Use simple words, short sentences, and clear examples:

{text}

Make it accessible for students while keeping the key concepts intact."""
    
    response = call_together_ai(prompt)
    return jsonify({'simplified': response})

@app.route('/api/study-plan', methods=['POST'])
def generate_study_plan():
    """Generate smart study plan"""
    data = request.get_json()
    subjects = data.get('subjects', [])
    target_date = data.get('target_date', '')
    daily_hours = data.get('daily_hours', 2)
    
    if not subjects:
        return jsonify({'error': 'No subjects provided'}), 400
    
    subjects_text = ', '.join(subjects)
    prompt = f"""Create a study plan for these subjects: {subjects_text}
Target completion: {target_date}
Daily study time: {daily_hours} hours

Provide a weekly breakdown with:
- Daily topics to cover
- Time allocation per subject
- Recommended study methods
- Review sessions"""
    
    response = call_together_ai(prompt, max_tokens=1000)
    return jsonify({'plan': response})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
