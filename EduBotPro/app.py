import os
import logging
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "edubot-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(messages, model="mistralai/Mixtral-8x7B-Instruct-v0.1",):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return f"I'm sorry, I'm having trouble connecting to my AI brain right now. Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle general chat messages"""
    try:
        data = request.json
        user_message = data.get('message', '')
        learning_style = data.get('learning_style', 'balanced')
        
        # Customize system prompt based on learning style
        style_prompts = {
            'visual': "Explain concepts using visual descriptions, diagrams explanations, and spatial relationships. Use analogies and metaphors.",
            'text': "Provide detailed, comprehensive text explanations with clear step-by-step breakdowns.",
            'examples': "Always start with concrete examples before explaining concepts. Use practical applications and real-world scenarios."
        }
        
        system_prompt = f"You are EduBot, a friendly AI tutor. {style_prompts.get(learning_style, 'Provide clear, helpful educational explanations.')} Keep responses concise but informative."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/subject-tutor', methods=['POST'])
def subject_tutor():
    """Handle subject-specific tutoring"""
    try:
        data = request.json
        subject = data.get('subject', '')
        topic = data.get('topic', '')
        
        system_prompt = f"You are an expert {subject} tutor. Provide a mini-lesson on {topic}, then give 2-3 practice questions, and end with a quick quiz question. Format your response with clear sections: **Mini Lesson**, **Practice Questions**, and **Quiz Question**."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Teach me about {topic} in {subject}"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Subject tutor error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/generate-notes', methods=['POST'])
def generate_notes():
    """Generate organized notes for a topic"""
    try:
        data = request.json
        topic = data.get('topic', '')
        
        system_prompt = "You are a note-taking expert. Create well-organized study notes with bullet points, key concepts, examples, and a summary. Format with clear headings and bullet points."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Create comprehensive study notes for: {topic}"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Note generation error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/goal-planner', methods=['POST'])
def goal_planner():
    """Break down learning goals into micro-tasks"""
    try:
        data = request.json
        goal = data.get('goal', '')
        timeframe = data.get('timeframe', '7 days')
        
        system_prompt = f"You are a study planning expert. Break down the learning goal into daily micro-tasks over {timeframe}. Provide a structured daily plan with specific, actionable tasks."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Create a study plan for: {goal}"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Goal planning error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/homework-help', methods=['POST'])
def homework_help():
    """Explain homework problems step-by-step"""
    try:
        data = request.json
        question = data.get('question', '')
        subject = data.get('subject', '')
        
        system_prompt = f"You are a {subject} tutor helping with homework. Provide a step-by-step explanation of how to solve this problem. Don't just give the answer - explain the reasoning and methodology behind each step."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Help me understand and solve this problem: {question}"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Homework help error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/daily-challenge', methods=['POST'])
def daily_challenge():
    """Generate daily learning challenges"""
    try:
        data = request.json
        subject = data.get('subject', 'general')
        difficulty = data.get('difficulty', 'medium')
        
        system_prompt = f"Create a {difficulty} difficulty daily challenge for {subject}. Include the problem, expected solution approach, and learning objective. Make it engaging and educational."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Generate today's challenge for {subject} at {difficulty} level"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Daily challenge error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/create-quiz', methods=['POST'])
def create_quiz():
    """Generate quiz questions for a topic"""
    try:
        data = request.json
        topic = data.get('topic', '')
        num_questions = data.get('num_questions', 5)
        
        system_prompt = f"Create exactly {num_questions} multiple choice questions about {topic}. Format each question with 4 options (A, B, C, D) and clearly indicate the correct answer. Make questions educational and progressively challenging."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Create a quiz with {num_questions} questions about {topic}"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Quiz creation error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/study-motivation', methods=['POST'])
def study_motivation():
    """Provide motivational messages for study breaks"""
    try:
        data = request.json
        study_time = data.get('study_time', 25)
        subject = data.get('subject', '')
        
        system_prompt = f"You are a motivational study coach. Provide encouraging and energizing messages for someone who just completed a {study_time}-minute study session on {subject}. Keep it brief, positive, and motivating."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"I just studied {subject} for {study_time} minutes. Give me motivation!"}
        ]
        
        response = call_together_ai(messages)
        return jsonify({"response": response})
    except Exception as e:
        logging.error(f"Study motivation error: {str(e)}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
