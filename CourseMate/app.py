import os
import logging
from flask import Flask, render_template_string, request, jsonify, send_from_directory
import requests
import json
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "coursemate-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_prompt="You are a helpful educational assistant."):
    """Make API call to Together AI"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 1000,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=data)
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return "Error: Unable to generate AI response. Please check your API key."
    except Exception as e:
        logging.error(f"Together AI API exception: {str(e)}")
        return "Error: Unable to connect to AI service."

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/summarize', methods=['POST'])
def summarize_topic():
    """Generate AI summary for a topic"""
    data = request.get_json()
    topic = data.get('topic', '')
    course = data.get('course', '')
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    prompt = f"""
    Please provide a comprehensive summary for the topic "{topic}" in the context of {course if course else 'general studies'}.
    
    Include:
    1. A clear summary (2-3 paragraphs)
    2. 3-5 key points
    3. 2-3 practical examples
    4. Important concepts to remember
    
    Format your response as structured text with clear headings.
    """
    
    system_prompt = "You are an expert educational tutor who creates clear, concise, and informative summaries for students."
    
    summary = call_together_ai(prompt, system_prompt)
    
    return jsonify({
        'summary': summary,
        'topic': topic,
        'course': course,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    """Generate AI flashcards from content"""
    data = request.get_json()
    content = data.get('content', '')
    topic = data.get('topic', '')
    
    if not content:
        return jsonify({'error': 'Content is required'}), 400
    
    prompt = f"""
    Based on the following content about "{topic}", create 5-8 flashcards for studying.
    
    Content: {content}
    
    Format each flashcard as:
    Q: [Question]
    A: [Answer]
    
    Make sure the questions test key concepts, definitions, and important facts.
    """
    
    system_prompt = "You are an educational expert who creates effective study flashcards that help students learn and remember key concepts."
    
    flashcards_text = call_together_ai(prompt, system_prompt)
    
    # Parse flashcards from the response
    flashcards = []
    lines = flashcards_text.split('\n')
    current_question = ""
    current_answer = ""
    
    for line in lines:
        line = line.strip()
        if line.startswith('Q:'):
            if current_question and current_answer:
                flashcards.append({
                    'question': current_question,
                    'answer': current_answer,
                    'id': len(flashcards) + 1
                })
            current_question = line[2:].strip()
            current_answer = ""
        elif line.startswith('A:'):
            current_answer = line[2:].strip()
    
    # Add the last flashcard
    if current_question and current_answer:
        flashcards.append({
            'question': current_question,
            'answer': current_answer,
            'id': len(flashcards) + 1
        })
    
    return jsonify({
        'flashcards': flashcards,
        'topic': topic,
        'total': len(flashcards)
    })

@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """Generate AI quiz questions"""
    data = request.get_json()
    topic = data.get('topic', '')
    course = data.get('course', '')
    difficulty = data.get('difficulty', 'medium')
    num_questions = data.get('num_questions', 5)
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    prompt = f"""
    Create a {difficulty} difficulty quiz with {num_questions} multiple choice questions about "{topic}" in {course if course else 'general studies'}.
    
    For each question, provide:
    - A clear question
    - 4 answer options (A, B, C, D)
    - The correct answer
    - A brief explanation of why the answer is correct
    
    Format as:
    Question 1: [question text]
    A) [option A]
    B) [option B] 
    C) [option C]
    D) [option D]
    Correct: [A/B/C/D]
    Explanation: [brief explanation]
    
    [Repeat for all questions]
    """
    
    system_prompt = "You are an experienced educator who creates well-structured quiz questions that test student understanding effectively."
    
    quiz_text = call_together_ai(prompt, system_prompt)
    
    # Parse quiz from the response
    questions = []
    lines = quiz_text.split('\n')
    current_question = {}
    
    for line in lines:
        line = line.strip()
        if line.startswith('Question'):
            if current_question and 'question' in current_question:
                questions.append(current_question)
            parts = line.split(':', 1)
            if len(parts) > 1:
                current_question = {
                    'id': len(questions) + 1,
                    'question': parts[1].strip(),
                    'options': [],
                    'correct': '',
                    'explanation': ''
                }
        elif line.startswith(('A)', 'B)', 'C)', 'D)')):
            if 'options' in current_question:
                current_question['options'].append(line[2:].strip())
        elif line.startswith('Correct:'):
            current_question['correct'] = line[8:].strip()
        elif line.startswith('Explanation:'):
            current_question['explanation'] = line[12:].strip()
    
    # Add the last question
    if current_question and 'question' in current_question:
        questions.append(current_question)
    
    return jsonify({
        'questions': questions,
        'topic': topic,
        'difficulty': difficulty,
        'total': len(questions)
    })

@app.route('/api/generate-study-plan', methods=['POST'])
def generate_study_plan():
    """Generate AI study schedule"""
    data = request.get_json()
    subjects = data.get('subjects', [])
    available_hours = data.get('available_hours', 2)
    days = data.get('days', 7)
    
    if not subjects:
        return jsonify({'error': 'Subjects are required'}), 400
    
    subjects_text = ', '.join(subjects)
    
    prompt = f"""
    Create a personalized study schedule for the following subjects: {subjects_text}
    
    Available study time: {available_hours} hours per day
    Duration: {days} days
    
    Please provide:
    1. A day-by-day breakdown
    2. Time allocation for each subject
    3. Recommended study techniques for each subject
    4. Break intervals and rest periods
    5. Review and revision sessions
    
    Make it practical and achievable for a student.
    """
    
    system_prompt = "You are a study planning expert who creates realistic and effective study schedules that help students succeed."
    
    study_plan = call_together_ai(prompt, system_prompt)
    
    return jsonify({
        'study_plan': study_plan,
        'subjects': subjects,
        'daily_hours': available_hours,
        'duration_days': days,
        'created_at': datetime.now().isoformat()
    })

@app.route('/api/generate-revision-summary', methods=['POST'])
def generate_revision_summary():
    """Generate AI revision summary"""
    data = request.get_json()
    course = data.get('course', '')
    topics = data.get('topics', [])
    
    if not course or not topics:
        return jsonify({'error': 'Course and topics are required'}), 400
    
    topics_text = ', '.join(topics)
    
    prompt = f"""
    Create a comprehensive revision summary for the course "{course}" covering these topics: {topics_text}
    
    Include:
    1. Key concepts for each topic
    2. Important formulas, definitions, or facts
    3. Common exam questions or problem types
    4. Quick review points
    5. Memory aids or mnemonics
    6. Connections between topics
    
    Make it concise but comprehensive for effective revision.
    """
    
    system_prompt = "You are a master teacher who creates excellent revision materials that help students review and remember key concepts efficiently."
    
    revision_summary = call_together_ai(prompt, system_prompt)
    
    return jsonify({
        'revision_summary': revision_summary,
        'course': course,
        'topics': topics,
        'created_at': datetime.now().isoformat()
    })

@app.route('/api/suggest-resources', methods=['POST'])
def suggest_resources():
    """Generate AI resource suggestions"""
    data = request.get_json()
    topic = data.get('topic', '')
    course = data.get('course', '')
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    prompt = f"""
    Suggest helpful learning resources for the topic "{topic}" in {course if course else 'general studies'}.
    
    Please provide:
    1. Types of resources that would be helpful (videos, articles, books, etc.)
    2. Specific search terms to find good content
    3. Key concepts to look for in resources
    4. Recommended learning approaches
    5. Practice exercises or activities
    
    Focus on freely available and educational resources.
    """
    
    system_prompt = "You are an educational resource specialist who helps students find the best materials for learning any topic."
    
    suggestions = call_together_ai(prompt, system_prompt)
    
    return jsonify({
        'suggestions': suggestions,
        'topic': topic,
        'course': course,
        'created_at': datetime.now().isoformat()
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
