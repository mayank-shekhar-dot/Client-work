import os
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
from datetime import datetime, timedelta
import json
import requests

# Set up logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "schoolsync_secret_key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# In-memory storage for demo purposes (in production, use a database)
data_store = {
    'timetable': {
        'Monday': [
            {'time': '09:00-10:00', 'subject': 'Mathematics', 'teacher': 'Mr. Smith', 'room': 'A101'},
            {'time': '10:00-11:00', 'subject': 'English', 'teacher': 'Ms. Johnson', 'room': 'B205'},
            {'time': '11:30-12:30', 'subject': 'Physics', 'teacher': 'Dr. Brown', 'room': 'C301'},
            {'time': '01:30-02:30', 'subject': 'Chemistry', 'teacher': 'Mrs. Davis', 'room': 'C302'},
            {'time': '02:30-03:30', 'subject': 'Biology', 'teacher': 'Mr. Wilson', 'room': 'C303'}
        ],
        'Tuesday': [
            {'time': '09:00-10:00', 'subject': 'History', 'teacher': 'Ms. Taylor', 'room': 'D401'},
            {'time': '10:00-11:00', 'subject': 'Geography', 'teacher': 'Mr. Anderson', 'room': 'D402'},
            {'time': '11:30-12:30', 'subject': 'Mathematics', 'teacher': 'Mr. Smith', 'room': 'A101'},
            {'time': '01:30-02:30', 'subject': 'Computer Science', 'teacher': 'Dr. Lee', 'room': 'E501'},
            {'time': '02:30-03:30', 'subject': 'Physical Education', 'teacher': 'Coach Miller', 'room': 'Gym'}
        ],
        'Wednesday': [
            {'time': '09:00-10:00', 'subject': 'English', 'teacher': 'Ms. Johnson', 'room': 'B205'},
            {'time': '10:00-11:00', 'subject': 'Physics', 'teacher': 'Dr. Brown', 'room': 'C301'},
            {'time': '11:30-12:30', 'subject': 'Chemistry', 'teacher': 'Mrs. Davis', 'room': 'C302'},
            {'time': '01:30-02:30', 'subject': 'Art', 'teacher': 'Ms. Garcia', 'room': 'F601'},
            {'time': '02:30-03:30', 'subject': 'Music', 'teacher': 'Mr. Thompson', 'room': 'F602'}
        ],
        'Thursday': [
            {'time': '09:00-10:00', 'subject': 'Biology', 'teacher': 'Mr. Wilson', 'room': 'C303'},
            {'time': '10:00-11:00', 'subject': 'Mathematics', 'teacher': 'Mr. Smith', 'room': 'A101'},
            {'time': '11:30-12:30', 'subject': 'History', 'teacher': 'Ms. Taylor', 'room': 'D401'},
            {'time': '01:30-02:30', 'subject': 'English', 'teacher': 'Ms. Johnson', 'room': 'B205'},
            {'time': '02:30-03:30', 'subject': 'Computer Science', 'teacher': 'Dr. Lee', 'room': 'E501'}
        ],
        'Friday': [
            {'time': '09:00-10:00', 'subject': 'Geography', 'teacher': 'Mr. Anderson', 'room': 'D402'},
            {'time': '10:00-11:00', 'subject': 'Physics', 'teacher': 'Dr. Brown', 'room': 'C301'},
            {'time': '11:30-12:30', 'subject': 'Chemistry', 'teacher': 'Mrs. Davis', 'room': 'C302'},
            {'time': '01:30-02:30', 'subject': 'Physical Education', 'teacher': 'Coach Miller', 'room': 'Gym'},
            {'time': '02:30-03:30', 'subject': 'Study Hall', 'teacher': 'Various', 'room': 'Library'}
        ]
    },
    'attendance': [],
    'assignments': [
        {
            'id': 1,
            'subject': 'Mathematics',
            'title': 'Calculus Problem Set 3',
            'description': 'Complete problems 1-20 from Chapter 5',
            'due_date': '2025-07-30',
            'status': 'pending'
        },
        {
            'id': 2,
            'subject': 'English',
            'title': 'Essay on Shakespeare',
            'description': 'Write a 1000-word essay on Hamlet',
            'due_date': '2025-08-02',
            'status': 'pending'
        },
        {
            'id': 3,
            'subject': 'Physics',
            'title': 'Lab Report - Motion',
            'description': 'Complete lab report on projectile motion experiment',
            'due_date': '2025-07-28',
            'status': 'complete'
        }
    ],
    'study_materials': {
        'Mathematics': [
            {'name': 'Calculus Notes Chapter 1-5', 'type': 'PDF', 'size': '2.3 MB'},
            {'name': 'Practice Problems Set', 'type': 'DOC', 'size': '1.1 MB'},
            {'name': 'Formula Sheet', 'type': 'PDF', 'size': '0.5 MB'}
        ],
        'Physics': [
            {'name': 'Mechanics Study Guide', 'type': 'PDF', 'size': '3.2 MB'},
            {'name': 'Lab Manual', 'type': 'PDF', 'size': '4.1 MB'},
            {'name': 'Past Exam Papers', 'type': 'ZIP', 'size': '5.7 MB'}
        ],
        'Chemistry': [
            {'name': 'Organic Chemistry Notes', 'type': 'PDF', 'size': '2.8 MB'},
            {'name': 'Periodic Table Reference', 'type': 'PDF', 'size': '0.8 MB'},
            {'name': 'Reaction Mechanisms', 'type': 'DOC', 'size': '1.9 MB'}
        ]
    },
    'notices': [
        {
            'id': 1,
            'title': 'Mid-term Examinations Schedule',
            'content': 'Mid-term examinations will begin from August 15th. Please check the detailed schedule on the notice board.',
            'date': '2025-07-25',
            'priority': 'high',
            'pinned': True
        },
        {
            'id': 2,
            'title': 'Library Hours Extended',
            'content': 'Library will remain open until 8 PM during exam period.',
            'date': '2025-07-24',
            'priority': 'medium',
            'pinned': False
        },
        {
            'id': 3,
            'title': 'Science Fair Registration Open',
            'content': 'Registration for the annual science fair is now open. Last date to register: August 5th.',
            'date': '2025-07-23',
            'priority': 'low',
            'pinned': False
        }
    ],
    'events': [
        {'date': '2025-08-01', 'title': 'Science Fair', 'type': 'event'},
        {'date': '2025-08-15', 'title': 'Mid-term Exams Begin', 'type': 'exam'},
        {'date': '2025-08-20', 'title': 'Independence Day Holiday', 'type': 'holiday'},
        {'date': '2025-09-05', 'title': 'Teachers Day Celebration', 'type': 'event'}
    ],
    'progress_data': {
        'subjects': ['Mathematics', 'Physics', 'Chemistry', 'English', 'History'],
        'scores': [85, 78, 92, 88, 76],
        'attendance': [95, 88, 98, 92, 85]
    }
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/timetable')
def get_timetable():
    """Get timetable data"""
    return jsonify(data_store['timetable'])

@app.route('/api/attendance', methods=['GET', 'POST'])
def handle_attendance():
    """Handle attendance tracking"""
    if request.method == 'POST':
        attendance_data = request.json
        attendance_data['timestamp'] = datetime.now().isoformat()
        data_store['attendance'].append(attendance_data)
        return jsonify({'status': 'success', 'message': 'Attendance recorded'})
    else:
        return jsonify(data_store['attendance'])

@app.route('/api/assignments', methods=['GET', 'POST', 'PUT'])
def handle_assignments():
    """Handle assignments"""
    if request.method == 'POST':
        assignment = request.json
        assignment['id'] = len(data_store['assignments']) + 1
        data_store['assignments'].append(assignment)
        return jsonify({'status': 'success', 'message': 'Assignment added'})
    elif request.method == 'PUT':
        assignment_id = request.json.get('id')
        for assignment in data_store['assignments']:
            if assignment['id'] == assignment_id:
                assignment.update(request.json)
                break
        return jsonify({'status': 'success', 'message': 'Assignment updated'})
    else:
        return jsonify(data_store['assignments'])

@app.route('/api/study-materials')
def get_study_materials():
    """Get study materials"""
    return jsonify(data_store['study_materials'])

@app.route('/api/notices', methods=['GET', 'POST'])
def handle_notices():
    """Handle notices"""
    if request.method == 'POST':
        notice = request.json
        notice['id'] = len(data_store['notices']) + 1
        notice['date'] = datetime.now().strftime('%Y-%m-%d')
        data_store['notices'].insert(0, notice)
        return jsonify({'status': 'success', 'message': 'Notice added'})
    else:
        return jsonify(data_store['notices'])

@app.route('/api/events')
def get_events():
    """Get calendar events"""
    return jsonify(data_store['events'])

@app.route('/api/progress')
def get_progress():
    """Get progress data for charts"""
    return jsonify(data_store['progress_data'])

@app.route('/api/ask-doubt', methods=['POST'])
def ask_doubt():
    """Handle AI-powered doubt resolution using Together AI"""
    try:
        question = request.json.get('question', '')
        
        if not question.strip():
            return jsonify({'error': 'Question cannot be empty'}), 400
        
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': "mistralai/Mixtral-8x7B-Instruct-v0.1",
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are a helpful educational assistant for school students. Provide clear, accurate, and educational answers to academic questions. Keep responses concise but informative.'
                },
                {
                    'role': 'user',
                    'content': question
                }
            ],
            'max_tokens': 500,
            'temperature': 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            answer = result['choices'][0]['message']['content']
            return jsonify({'answer': answer})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': 'AI service temporarily unavailable. Please try again later.'}), 500
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Network error calling Together AI: {str(e)}")
        return jsonify({'error': 'Network error. Please check your connection and try again.'}), 500
    except Exception as e:
        logging.error(f"Unexpected error in ask_doubt: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

@app.route('/api/motivational-quote')
def get_motivational_quote():
    """Get a random motivational quote"""
    quotes = [
        "The only way to do great work is to love what you do. - Steve Jobs",
        "Success is not final, failure is not fatal: it is the courage to continue that counts. - Winston Churchill",
        "Education is the most powerful weapon which you can use to change the world. - Nelson Mandela",
        "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
        "It is during our darkest moments that we must focus to see the light. - Aristotle",
        "Don't watch the clock; do what it does. Keep going. - Sam Levenson",
        "The way to get started is to quit talking and begin doing. - Walt Disney",
        "Your limitation—it's only your imagination.",
        "Push yourself, because no one else is going to do it for you.",
        "Great things never come from comfort zones."
    ]
    
    import random
    quote = random.choice(quotes)
    return jsonify({'quote': quote})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
