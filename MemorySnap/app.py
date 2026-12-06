import os
import logging
import base64
import json
import random
import time
from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "memory_snap_secret_key_2024")

# In-memory storage (clears on server restart)
memory_data = {}
user_sessions = {}

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

class MemoryItem:
    def __init__(self, content, item_type, tags=None, subject=None):
        self.id = str(int(time.time() * 1000))  # timestamp-based ID
        self.content = content
        self.type = item_type  # text, voice, image, pdf
        self.tags = tags or []
        self.subject = subject or "General"
        self.created_at = datetime.now()
        self.review_count = 0
        self.correct_count = 0
        self.next_review = datetime.now()
        self.difficulty = 2.5
        self.memory_strength = 0

class Flashcard:
    def __init__(self, question, answer, source_item_id):
        self.id = str(int(time.time() * 1000) + random.randint(1, 999))
        self.question = question
        self.answer = answer
        self.source_item_id = source_item_id
        self.created_at = datetime.now()
        self.review_count = 0
        self.correct_count = 0
        self.next_review = datetime.now()
        self.difficulty = 2.5

class User:
    def __init__(self, session_id):
        self.session_id = session_id
        self.xp = 0
        self.level = 1
        self.streak = 0
        self.badges = []
        self.last_activity = datetime.now()
        self.items = {}
        self.flashcards = {}
        self.quiz_history = []

def get_user_session():
    if 'session_id' not in session:
        session['session_id'] = str(int(time.time() * 1000))
    
    session_id = session['session_id']
    if session_id not in user_sessions:
        user_sessions[session_id] = User(session_id)
    
    return user_sessions[session_id]

def call_together_ai(prompt, max_tokens=1000):
    """Call Together AI API for content processing"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            logging.error(f"Together AI API error: {response.status_code}")
            return "AI service temporarily unavailable"
    except Exception as e:
        logging.error(f"Together AI API exception: {e}")
        return "AI service temporarily unavailable"

def calculate_next_review(difficulty, performance):
    """Calculate next review time using spaced repetition algorithm"""
    if performance >= 3:  # Correct answer
        interval = max(1, int(difficulty * (1.3 + (performance - 3) * 0.1)))
    else:  # Incorrect answer
        interval = 1
        difficulty = max(1.3, difficulty - 0.2)
    
    next_review = datetime.now() + timedelta(days=interval)
    new_difficulty = difficulty + (0.1 - (5 - performance) * (0.08 + (5 - performance) * 0.02))
    
    return next_review, max(1.3, new_difficulty)

def calculate_memory_strength(item):
    """Calculate memory strength based on review history"""
    if item.review_count == 0:
        return 0
    accuracy = item.correct_count / item.review_count
    recency_factor = max(0.1, 1 - (datetime.now() - item.created_at).days / 30)
    return min(100, int(accuracy * recency_factor * 100))

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/add_item', methods=['POST'])
def add_item():
    user = get_user_session()
    data = request.json
    
    item = MemoryItem(
        content=data['content'],
        item_type=data['type'],
        tags=data.get('tags', []),
        subject=data.get('subject', 'General')
    )
    
    user.items[item.id] = item
    user.xp += 10
    
    # Check for level up
    new_level = int(user.xp / 100) + 1
    if new_level > user.level:
        user.level = new_level
        user.badges.append(f"Level {new_level} Achiever")
    
    return jsonify({
        'success': True,
        'item_id': item.id,
        'xp': user.xp,
        'level': user.level
    })

@app.route('/api/generate_flashcards', methods=['POST'])
def generate_flashcards():
    user = get_user_session()
    data = request.json
    item_id = data['item_id']
    
    if item_id not in user.items:
        return jsonify({'success': False, 'error': 'Item not found'})
    
    item = user.items[item_id]
    
    # Use Together AI to generate flashcards
    prompt = f"""
    Create 3-5 flashcards from the following content. Format as JSON with 'question' and 'answer' fields:
    
    Content: {item.content}
    
    Generate questions that test understanding, not just memorization. Include different types like:
    - Factual recall
    - Conceptual understanding
    - Application questions
    
    Return only valid JSON array format.
    """
    
    ai_response = call_together_ai(prompt)
    
    try:
        # Try to parse AI response as JSON
        flashcard_data = json.loads(ai_response)
        if not isinstance(flashcard_data, list):
            flashcard_data = [flashcard_data]
    except:
        # Fallback: create basic flashcards
        content_lines = item.content.split('\n')
        flashcard_data = []
        for i, line in enumerate(content_lines[:3]):
            if len(line.strip()) > 10:
                flashcard_data.append({
                    'question': f"What is the key point #{i+1}?",
                    'answer': line.strip()
                })
    
    created_flashcards = []
    for card_data in flashcard_data:
        if 'question' in card_data and 'answer' in card_data:
            flashcard = Flashcard(
                question=card_data['question'],
                answer=card_data['answer'],
                source_item_id=item_id
            )
            user.flashcards[flashcard.id] = flashcard
            created_flashcards.append({
                'id': flashcard.id,
                'question': flashcard.question,
                'answer': flashcard.answer
            })
    
    user.xp += 20
    return jsonify({
        'success': True,
        'flashcards': created_flashcards,
        'xp': user.xp
    })

@app.route('/api/generate_quiz', methods=['POST'])
def generate_quiz():
    user = get_user_session()
    data = request.json
    item_id = data['item_id']
    
    if item_id not in user.items:
        return jsonify({'success': False, 'error': 'Item not found'})
    
    item = user.items[item_id]
    
    # Use Together AI to generate quiz questions
    prompt = f"""
    Create a mini-quiz with 3 questions from this content. Include:
    - 1 multiple choice question (4 options)
    - 1 fill-in-the-blank question
    - 1 short answer question
    
    Content: {item.content}
    
    Format as JSON with this structure:
    [
        {{
            "type": "mcq",
            "question": "Question text",
            "options": ["A", "B", "C", "D"],
            "correct": 0
        }},
        {{
            "type": "fill",
            "question": "Question with _____ blank",
            "answer": "correct word"
        }},
        {{
            "type": "short",
            "question": "Short answer question",
            "answer": "expected answer"
        }}
    ]
    """
    
    ai_response = call_together_ai(prompt)
    
    try:
        quiz_data = json.loads(ai_response)
    except:
        # Fallback quiz
        quiz_data = [
            {
                "type": "short",
                "question": f"Summarize the main points from: {item.content[:100]}...",
                "answer": "User-generated summary"
            }
        ]
    
    return jsonify({
        'success': True,
        'quiz': quiz_data
    })

@app.route('/api/submit_quiz', methods=['POST'])
def submit_quiz():
    user = get_user_session()
    data = request.json
    answers = data['answers']
    quiz = data['quiz']
    
    score = 0
    total = len(quiz)
    
    for i, question in enumerate(quiz):
        user_answer = answers.get(str(i), '')
        if question['type'] == 'mcq':
            if int(user_answer) == question['correct']:
                score += 1
        elif question['type'] == 'fill':
            if user_answer.lower().strip() in question['answer'].lower():
                score += 1
        elif question['type'] == 'short':
            # Simple keyword matching for short answers
            keywords = question['answer'].lower().split()
            user_keywords = user_answer.lower().split()
            if any(keyword in user_keywords for keyword in keywords):
                score += 1
    
    percentage = (score / total) * 100 if total > 0 else 0
    user.xp += int(percentage / 10)  # 10 XP per 10% score
    
    # Update streak
    if percentage >= 70:
        user.streak += 1
        if user.streak % 7 == 0:
            user.badges.append(f"{user.streak}-Day Streak Master")
    else:
        user.streak = 0
    
    user.quiz_history.append({
        'score': score,
        'total': total,
        'percentage': percentage,
        'date': datetime.now().isoformat()
    })
    
    return jsonify({
        'success': True,
        'score': score,
        'total': total,
        'percentage': percentage,
        'xp': user.xp,
        'streak': user.streak
    })

@app.route('/api/get_items')
def get_items():
    user = get_user_session()
    items = []
    
    for item in user.items.values():
        item.memory_strength = calculate_memory_strength(item)
        items.append({
            'id': item.id,
            'content': item.content[:200] + '...' if len(item.content) > 200 else item.content,
            'type': item.type,
            'tags': item.tags,
            'subject': item.subject,
            'created_at': item.created_at.isoformat(),
            'memory_strength': item.memory_strength,
            'review_count': item.review_count
        })
    
    return jsonify({
        'success': True,
        'items': sorted(items, key=lambda x: x['created_at'], reverse=True)
    })

@app.route('/api/get_flashcards')
def get_flashcards():
    user = get_user_session()
    flashcards = []
    
    for card in user.flashcards.values():
        flashcards.append({
            'id': card.id,
            'question': card.question,
            'answer': card.answer,
            'review_count': card.review_count,
            'next_review': card.next_review.isoformat()
        })
    
    return jsonify({
        'success': True,
        'flashcards': flashcards
    })

@app.route('/api/review_flashcard', methods=['POST'])
def review_flashcard():
    user = get_user_session()
    data = request.json
    card_id = data['card_id']
    performance = data['performance']  # 1-5 scale
    
    if card_id not in user.flashcards:
        return jsonify({'success': False, 'error': 'Flashcard not found'})
    
    card = user.flashcards[card_id]
    card.review_count += 1
    
    if performance >= 3:
        card.correct_count += 1
    
    card.next_review, card.difficulty = calculate_next_review(card.difficulty, performance)
    
    user.xp += performance * 2
    
    return jsonify({
        'success': True,
        'next_review': card.next_review.isoformat(),
        'xp': user.xp
    })

@app.route('/api/get_stats')
def get_stats():
    user = get_user_session()
    
    total_items = len(user.items)
    total_flashcards = len(user.flashcards)
    avg_memory_strength = 0
    
    if total_items > 0:
        strengths = [calculate_memory_strength(item) for item in user.items.values()]
        avg_memory_strength = sum(strengths) / len(strengths)
    
    recent_quiz_scores = [q['percentage'] for q in user.quiz_history[-10:]]
    avg_quiz_score = sum(recent_quiz_scores) / len(recent_quiz_scores) if recent_quiz_scores else 0
    
    return jsonify({
        'success': True,
        'stats': {
            'xp': user.xp,
            'level': user.level,
            'streak': user.streak,
            'badges': user.badges,
            'total_items': total_items,
            'total_flashcards': total_flashcards,
            'avg_memory_strength': round(avg_memory_strength, 1),
            'avg_quiz_score': round(avg_quiz_score, 1),
            'quiz_history': user.quiz_history[-5:]  # Last 5 quizzes
        }
    })

@app.route('/api/daily_challenge')
def daily_challenge():
    user = get_user_session()
    
    if not user.items:
        return jsonify({'success': False, 'error': 'No items available for challenge'})
    
    # Select random items for daily challenge
    items = list(user.items.values())
    challenge_items = random.sample(items, min(3, len(items)))
    
    challenge = []
    for item in challenge_items:
        challenge.append({
            'id': item.id,
            'content': item.content[:150] + '...' if len(item.content) > 150 else item.content,
            'created_days_ago': (datetime.now() - item.created_at).days
        })
    
    return jsonify({
        'success': True,
        'challenge': challenge
    })

@app.route('/api/export_data', methods=['POST'])
def export_data():
    user = get_user_session()
    data = request.json
    export_type = data.get('type', 'pdf')
    
    if export_type == 'flashcards':
        # Export flashcards as text format
        export_content = "# Flashcard Export\n\n"
        for card in user.flashcards.values():
            export_content += f"**Q:** {card.question}\n**A:** {card.answer}\n\n---\n\n"
    
    elif export_type == 'cheatsheet':
        # Export items as cheat sheet
        export_content = "# Memory Cheat Sheet\n\n"
        for item in user.items.values():
            export_content += f"## {item.subject}\n"
            export_content += f"**Tags:** {', '.join(item.tags)}\n"
            export_content += f"**Content:** {item.content}\n\n---\n\n"
    
    else:  # PDF format
        export_content = "# Memory Export\n\n"
        export_content += f"**User Stats:**\n"
        export_content += f"- Level: {user.level}\n"
        export_content += f"- XP: {user.xp}\n"
        export_content += f"- Streak: {user.streak}\n\n"
        
        export_content += "## Items\n\n"
        for item in user.items.values():
            export_content += f"### {item.subject}\n"
            export_content += f"{item.content}\n\n"
    
    return jsonify({
        'success': True,
        'content': export_content,
        'filename': f'memory_export_{export_type}_{datetime.now().strftime("%Y%m%d")}.txt'
    })

@app.route('/api/voice_to_text', methods=['POST'])
def voice_to_text():
    """Handle voice-to-text conversion (placeholder for actual implementation)"""
    # In a real implementation, you would process the audio file here
    # For now, return a placeholder response
    return jsonify({
        'success': True,
        'text': 'Voice-to-text feature activated. Please use browser speech recognition.'
    })

@app.route('/api/ocr_text', methods=['POST'])
def ocr_text():
    """Handle OCR text extraction (placeholder for actual implementation)"""
    # In a real implementation, you would process the image file here
    # For now, return a placeholder response
    return jsonify({
        'success': True,
        'text': 'OCR feature activated. Text extracted from image.'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
