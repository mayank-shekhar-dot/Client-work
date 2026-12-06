import os
import json
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
import requests
import speech_recognition as sr
import tempfile
import wave
import base64
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "classcrate-ai-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Global storage for session data (since no authentication)
session_data = {
    "notes": [],
    "assignments": [],
    "quizzes": [],
    "grades": [],
    "schedule": [],
    "lesson_plans": [],
    "progress_data": {
        "study_hours": [],
        "quiz_scores": [],
        "assignments_completed": 0,
        "notes_created": 0
    }
}

def call_together_ai(prompt, system_message="You are a helpful educational assistant."):
    """Call Together AI API with the given prompt"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return f"Error: Unable to process request. Status code: {response.status_code}"
            
    except Exception as e:
        logging.error(f"Error calling Together AI: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/dashboard_data')
def dashboard_data():
    """Get dashboard data"""
    return jsonify({
        'notes_count': len(session_data['notes']),
        'assignments_count': len(session_data['assignments']),
        'quizzes_count': len(session_data['quizzes']),
        'progress_data': session_data['progress_data']
    })

@app.route('/api/summarize_notes', methods=['POST'])
def summarize_notes():
    """AI-powered note summarization"""
    try:
        content = request.json.get('content', '')
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        prompt = f"""
        Please summarize the following educational content in a clear, structured format:
        
        Content: {content}
        
        Provide:
        1. Main topics covered
        2. Key concepts and definitions
        3. Important points to remember
        4. Suggested study focus areas
        """
        
        system_message = "You are an expert educational content summarizer. Create concise, well-structured summaries that help students learn effectively."
        
        summary = call_together_ai(prompt, system_message)
        
        # Store the note
        note = {
            'id': len(session_data['notes']) + 1,
            'title': f"Note {len(session_data['notes']) + 1}",
            'content': content,
            'summary': summary,
            'created_at': datetime.now().isoformat(),
            'tags': extract_tags(content)
        }
        session_data['notes'].append(note)
        session_data['progress_data']['notes_created'] += 1
        
        return jsonify({
            'success': True,
            'summary': summary,
            'note_id': note['id']
        })
        
    except Exception as e:
        logging.error(f"Error summarizing notes: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/solve_doubt', methods=['POST'])
def solve_doubt():
    """AI doubt solver"""
    try:
        question = request.json.get('question', '')
        subject = request.json.get('subject', 'General')
        
        if not question:
            return jsonify({'error': 'No question provided'}), 400
        
        prompt = f"""
        Subject: {subject}
        Question: {question}
        
        Please provide a comprehensive answer that includes:
        1. Clear explanation of the concept
        2. Step-by-step solution (if applicable)
        3. Related concepts to explore
        4. Practice tips or examples
        
        Make the answer educational and easy to understand for students.
        """
        
        system_message = "You are an expert tutor who explains complex concepts in simple terms. Always provide educational, accurate, and helpful responses."
        
        answer = call_together_ai(prompt, system_message)
        
        return jsonify({
            'success': True,
            'answer': answer,
            'subject': subject
        })
        
    except Exception as e:
        logging.error(f"Error solving doubt: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_quiz', methods=['POST'])
def generate_quiz():
    """Auto quiz generator from notes/content"""
    try:
        content = request.json.get('content', '')
        difficulty = request.json.get('difficulty', 'medium')
        num_questions = request.json.get('num_questions', 5)
        
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        prompt = f"""
        Based on the following content, create a quiz with {num_questions} questions at {difficulty} difficulty level:
        
        Content: {content}
        
        Format each question as JSON with the following structure:
        {{
            "question": "Question text",
            "options": ["A", "B", "C", "D"],
            "correct_answer": "A",
            "explanation": "Why this is correct"
        }}
        
        Provide the complete quiz as a JSON array of questions.
        """
        
        system_message = "You are an expert quiz creator. Generate educational, challenging questions that test understanding of the content. Always return valid JSON format."
        
        quiz_response = call_together_ai(prompt, system_message)
        
        try:
            # Extract JSON from response
            json_start = quiz_response.find('[')
            json_end = quiz_response.rfind(']') + 1
            quiz_json = quiz_response[json_start:json_end]
            quiz_questions = json.loads(quiz_json)
        except:
            # Fallback if JSON parsing fails
            quiz_questions = create_fallback_quiz(content, num_questions)
        
        # Store the quiz
        quiz = {
            'id': len(session_data['quizzes']) + 1,
            'title': f"Quiz {len(session_data['quizzes']) + 1}",
            'questions': quiz_questions,
            'difficulty': difficulty,
            'created_at': datetime.now().isoformat()
        }
        session_data['quizzes'].append(quiz)
        
        return jsonify({
            'success': True,
            'quiz': quiz
        })
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/homework_assistant', methods=['POST'])
def homework_assistant():
    """AI homework assistant bot"""
    try:
        homework_text = request.json.get('homework_text', '')
        question_type = request.json.get('question_type', 'help')
        
        if not homework_text:
            return jsonify({'error': 'No homework content provided'}), 400
        
        if question_type == 'help':
            prompt = f"""
            Help me understand this homework assignment:
            
            {homework_text}
            
            Please provide:
            1. What is being asked
            2. Approach to solve it
            3. Key concepts needed
            4. Step-by-step guidance (without giving direct answers)
            5. Tips for success
            """
        elif question_type == 'check':
            prompt = f"""
            Please review this homework solution and provide feedback:
            
            {homework_text}
            
            Provide:
            1. What's done well
            2. Areas for improvement
            3. Suggestions for better approach
            4. Concept clarifications if needed
            """
        else:
            prompt = f"""
            Analyze this homework content:
            
            {homework_text}
            
            Provide educational guidance and support.
            """
        
        system_message = "You are a helpful homework assistant. Guide students to learn and understand rather than giving direct answers. Encourage critical thinking and proper learning methods."
        
        assistance = call_together_ai(prompt, system_message)
        
        return jsonify({
            'success': True,
            'assistance': assistance,
            'type': question_type
        })
        
    except Exception as e:
        logging.error(f"Error with homework assistant: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_lesson_plan', methods=['POST'])
def generate_lesson_plan():
    """AI lesson plan generator for teachers"""
    try:
        subject = request.json.get('subject', '')
        topic = request.json.get('topic', '')
        duration = request.json.get('duration', '60')
        grade_level = request.json.get('grade_level', 'High School')
        
        if not subject or not topic:
            return jsonify({'error': 'Subject and topic are required'}), 400
        
        prompt = f"""
        Create a comprehensive lesson plan for:
        
        Subject: {subject}
        Topic: {topic}
        Duration: {duration} minutes
        Grade Level: {grade_level}
        
        Include:
        1. Learning objectives
        2. Materials needed
        3. Lesson structure with time allocations
        4. Activities and exercises
        5. Assessment methods
        6. Homework assignments
        7. Extension activities for advanced students
        """
        
        system_message = "You are an experienced educator creating detailed, practical lesson plans. Focus on engaging activities, clear objectives, and effective teaching strategies."
        
        lesson_plan = call_together_ai(prompt, system_message)
        
        # Store the lesson plan
        plan = {
            'id': len(session_data['lesson_plans']) + 1,
            'subject': subject,
            'topic': topic,
            'duration': duration,
            'grade_level': grade_level,
            'content': lesson_plan,
            'created_at': datetime.now().isoformat()
        }
        session_data['lesson_plans'].append(plan)
        
        return jsonify({
            'success': True,
            'lesson_plan': lesson_plan,
            'plan_id': plan['id']
        })
        
    except Exception as e:
        logging.error(f"Error generating lesson plan: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload_assignment', methods=['POST'])
def upload_assignment():
    """Upload and process assignment"""
    try:
        title = request.form.get('title', '')
        description = request.form.get('description', '')
        due_date = request.form.get('due_date', '')
        
        if not title:
            return jsonify({'error': 'Assignment title is required'}), 400
        
        assignment = {
            'id': len(session_data['assignments']) + 1,
            'title': title,
            'description': description,
            'due_date': due_date,
            'status': 'pending',
            'created_at': datetime.now().isoformat()
        }
        session_data['assignments'].append(assignment)
        
        return jsonify({
            'success': True,
            'assignment': assignment
        })
        
    except Exception as e:
        logging.error(f"Error uploading assignment: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/voice_to_text', methods=['POST'])
def voice_to_text():
    """Convert voice to text for notes"""
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        
        # Save audio to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            audio_file.save(tmp_file.name)
            
            # Use speech recognition
            recognizer = sr.Recognizer()
            with sr.AudioFile(tmp_file.name) as source:
                audio_data = recognizer.record(source)
                text = recognizer.recognize_google(audio_data)
        
        # Clean up temporary file
        os.unlink(tmp_file.name)
        
        return jsonify({
            'success': True,
            'text': text
        })
        
    except sr.UnknownValueError:
        return jsonify({'error': 'Could not understand audio'}), 400
    except sr.RequestError as e:
        return jsonify({'error': f'Speech recognition error: {str(e)}'}), 500
    except Exception as e:
        logging.error(f"Error with voice to text: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/get_notes')
def get_notes():
    """Get all notes"""
    return jsonify({
        'success': True,
        'notes': session_data['notes']
    })

@app.route('/api/get_assignments')
def get_assignments():
    """Get all assignments"""
    return jsonify({
        'success': True,
        'assignments': session_data['assignments']
    })

@app.route('/api/get_quizzes')
def get_quizzes():
    """Get all quizzes"""
    return jsonify({
        'success': True,
        'quizzes': session_data['quizzes']
    })

@app.route('/api/submit_quiz', methods=['POST'])
def submit_quiz():
    """Submit quiz answers and get score"""
    try:
        quiz_id = request.json.get('quiz_id')
        answers = request.json.get('answers', {})
        
        # Find the quiz
        quiz = None
        for q in session_data['quizzes']:
            if q['id'] == quiz_id:
                quiz = q
                break
        
        if not quiz:
            return jsonify({'error': 'Quiz not found'}), 404
        
        # Calculate score
        correct_answers = 0
        total_questions = len(quiz['questions'])
        results = []
        
        for i, question in enumerate(quiz['questions']):
            user_answer = answers.get(str(i), '')
            is_correct = user_answer == question['correct_answer']
            if is_correct:
                correct_answers += 1
            
            results.append({
                'question': question['question'],
                'user_answer': user_answer,
                'correct_answer': question['correct_answer'],
                'is_correct': is_correct,
                'explanation': question.get('explanation', '')
            })
        
        score = (correct_answers / total_questions) * 100
        
        # Store grade
        grade = {
            'id': len(session_data['grades']) + 1,
            'quiz_id': quiz_id,
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'submitted_at': datetime.now().isoformat()
        }
        session_data['grades'].append(grade)
        session_data['progress_data']['quiz_scores'].append(score)
        
        return jsonify({
            'success': True,
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'results': results
        })
        
    except Exception as e:
        logging.error(f"Error submitting quiz: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/update_progress', methods=['POST'])
def update_progress():
    """Update study progress"""
    try:
        activity_type = request.json.get('activity_type', '')
        duration = request.json.get('duration', 0)
        
        if activity_type == 'study':
            session_data['progress_data']['study_hours'].append({
                'date': datetime.now().isoformat(),
                'duration': duration
            })
        elif activity_type == 'assignment_completed':
            session_data['progress_data']['assignments_completed'] += 1
        
        return jsonify({
            'success': True,
            'progress_data': session_data['progress_data']
        })
        
    except Exception as e:
        logging.error(f"Error updating progress: {str(e)}")
        return jsonify({'error': str(e)}), 500

def extract_tags(content):
    """Extract tags from content using simple keyword matching"""
    tags = []
    keywords = {
        'math': ['equation', 'formula', 'calculate', 'solve', 'mathematics'],
        'science': ['experiment', 'hypothesis', 'theory', 'research', 'analysis'],
        'history': ['century', 'historical', 'ancient', 'timeline', 'civilization'],
        'literature': ['poem', 'author', 'character', 'plot', 'theme'],
        'language': ['grammar', 'vocabulary', 'syntax', 'pronunciation', 'translation']
    }
    
    content_lower = content.lower()
    for tag, words in keywords.items():
        if any(word in content_lower for word in words):
            tags.append(tag)
    
    return tags[:3]  # Return max 3 tags

def create_fallback_quiz(content, num_questions):
    """Create a fallback quiz when AI parsing fails"""
    questions = []
    for i in range(min(num_questions, 3)):
        questions.append({
            'question': f'Question {i+1} based on the provided content',
            'options': ['Option A', 'Option B', 'Option C', 'Option D'],
            'correct_answer': 'A',
            'explanation': 'This is a fallback question due to parsing issues.'
        })
    return questions

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
