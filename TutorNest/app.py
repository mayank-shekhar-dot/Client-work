import os
import logging
import json
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "tutornest-dev-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_BASE = "https://api.together.xyz/v1"

def call_together_api(prompt, model="mistralai/Mixtral-8x7B-Instruct-v0.1", max_tokens=1000):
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
        response = requests.post(f"{TOGETHER_API_BASE}/chat/completions", 
                               headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return f"Sorry, I'm having trouble connecting to the AI service. Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/explain', methods=['POST'])
def explain_doubt():
    """AI-powered doubt solver"""
    try:
        data = request.get_json()
        question = data.get('question', '')
        difficulty = data.get('difficulty', 'intermediate')
        
        if not question:
            return jsonify({"error": "Question is required"}), 400
        
        prompt = f"""You are TutorNest AI, an expert tutor. Explain the following question at {difficulty} level.
        Make your explanation clear, engaging, and educational. Use examples where helpful.
        
        Question: {question}
        
        Provide a comprehensive explanation that helps the student understand the concept."""
        
        explanation = call_together_api(prompt)
        
        return jsonify({
            "explanation": explanation,
            "difficulty": difficulty,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in explain_doubt: {str(e)}")
        return jsonify({"error": "Failed to generate explanation"}), 500

@app.route('/api/concept-builder', methods=['POST'])
def build_concept():
    """Interactive concept builder"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        
        if not topic:
            return jsonify({"error": "Topic is required"}), 400
        
        prompt = f"""Create a comprehensive concept explanation for: {topic}
        
        Provide:
        1. Clear definition
        2. Key characteristics/properties
        3. Real-world examples (at least 3)
        4. Common misconceptions
        5. Related concepts
        
        Format as structured information that's educational and easy to understand."""
        
        concept_info = call_together_api(prompt, max_tokens=1500)
        
        return jsonify({
            "topic": topic,
            "content": concept_info,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in build_concept: {str(e)}")
        return jsonify({"error": "Failed to build concept"}), 500

@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """AI quiz generator"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        num_questions = data.get('num_questions', 5)
        difficulty = data.get('difficulty', 'intermediate')
        
        if not topic:
            return jsonify({"error": "Topic is required"}), 400
        
        prompt = f"""Generate {num_questions} multiple choice questions about: {topic}
        Difficulty level: {difficulty}
        
        Format each question as:
        Q1: [Question text]
        A) [Option A]
        B) [Option B] 
        C) [Option C]
        D) [Option D]
        Correct Answer: [Letter]
        Explanation: [Brief explanation of why this is correct]
        
        Make questions educational and test real understanding, not just memorization."""
        
        quiz_content = call_together_api(prompt, max_tokens=2000)
        
        return jsonify({
            "topic": topic,
            "difficulty": difficulty,
            "num_questions": num_questions,
            "quiz_content": quiz_content,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in generate_quiz: {str(e)}")
        return jsonify({"error": "Failed to generate quiz"}), 500

@app.route('/api/summarize', methods=['POST'])
def summarize_text():
    """Text summarizer"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({"error": "Text is required"}), 400
        
        prompt = f"""Summarize the following text into clear, concise bullet points.
        Focus on key concepts, main ideas, and important details.
        Make it suitable for study notes.
        
        Text to summarize:
        {text}
        
        Provide bullet points that capture the essence of the content."""
        
        summary = call_together_api(prompt, max_tokens=1000)
        
        return jsonify({
            "original_length": len(text),
            "summary": summary,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in summarize_text: {str(e)}")
        return jsonify({"error": "Failed to summarize text"}), 500

@app.route('/api/concept-map', methods=['POST'])
def generate_concept_map():
    """Generate concept map data"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        
        if not topic:
            return jsonify({"error": "Topic is required"}), 400
        
        prompt = f"""Create a concept map structure for: {topic}
        
        Provide a hierarchical breakdown with:
        - Main topic at center
        - 4-6 subtopics branching from main topic
        - 2-3 details for each subtopic
        - Connections between related concepts
        
        Format as a structured text that shows relationships clearly."""
        
        concept_map = call_together_api(prompt, max_tokens=1200)
        
        return jsonify({
            "topic": topic,
            "concept_map": concept_map,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in generate_concept_map: {str(e)}")
        return jsonify({"error": "Failed to generate concept map"}), 500

@app.route('/api/practice-questions', methods=['POST'])
def generate_practice():
    """Generate practice questions for mini practice mode"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        question_type = data.get('type', 'mixed')  # mixed, mcq, short_answer
        
        if not topic:
            return jsonify({"error": "Topic is required"}), 400
        
        prompt = f"""Generate 5 practice questions about: {topic}
        Question type: {question_type}
        
        For each question provide:
        - Clear question text
        - Expected answer or answer choices
        - Difficulty level (1-5)
        - Time estimate to solve
        
        Make questions progressively challenging and educational."""
        
        practice_questions = call_together_api(prompt, max_tokens=1500)
        
        return jsonify({
            "topic": topic,
            "question_type": question_type,
            "questions": practice_questions,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in generate_practice: {str(e)}")
        return jsonify({"error": "Failed to generate practice questions"}), 500

@app.route('/api/chat', methods=['POST'])
def ai_tutor_chat():
    """AI Tutor Bot chat interface"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        context = data.get('context', '')
        
        if not message:
            return jsonify({"error": "Message is required"}), 400
        
        system_context = """You are TutorNest AI, a friendly and knowledgeable tutor. 
        Help students learn by providing clear explanations, asking follow-up questions,
        and encouraging critical thinking. Be patient, supportive, and educational."""
        
        full_prompt = f"{system_context}\n\nContext: {context}\n\nStudent: {message}\n\nTutor:"
        
        response = call_together_api(full_prompt, max_tokens=800)
        
        return jsonify({
            "response": response,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in ai_tutor_chat: {str(e)}")
        return jsonify({"error": "Failed to get AI response"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
