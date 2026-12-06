import os
import json
import logging
from flask import Flask, render_template_string, request, session, jsonify, redirect, url_for, send_from_directory
from datetime import datetime, timedelta
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "classquest_secret_key_default")

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Sample data structure - in production this would be a database
SUBJECTS = {
    "math": {"name": "Mathematics", "icon": "📐", "color": "#4CAF50"},
    "science": {"name": "Science", "icon": "🔬", "color": "#2196F3"},
    "english": {"name": "English", "icon": "📚", "color": "#FF9800"},
    "history": {"name": "History", "icon": "🏛️", "color": "#9C27B0"}
}

QUESTS = {
    "math": [
        {"id": 1, "title": "Algebra Foundations", "description": "Master basic algebraic concepts", "xp": 100, "completed": False},
        {"id": 2, "title": "Equation Solving", "description": "Learn to solve linear equations", "xp": 150, "completed": False},
        {"id": 3, "title": "Graphing Functions", "description": "Understand function graphs", "xp": 200, "completed": False}
    ],
    "science": [
        {"id": 1, "title": "Scientific Method", "description": "Learn the basics of scientific inquiry", "xp": 100, "completed": False},
        {"id": 2, "title": "Physics Fundamentals", "description": "Explore motion and forces", "xp": 150, "completed": False},
        {"id": 3, "title": "Chemical Reactions", "description": "Understand basic chemistry", "xp": 200, "completed": False}
    ]
}

ASSIGNMENTS = [
    {"id": 1, "title": "Math Homework #1", "subject": "math", "due_date": "2025-08-01", "status": "pending"},
    {"id": 2, "title": "Science Lab Report", "subject": "science", "due_date": "2025-08-03", "status": "submitted"},
    {"id": 3, "title": "English Essay", "subject": "english", "due_date": "2025-08-05", "status": "pending"}
]

WEEKLY_CHALLENGES = [
    {"id": 1, "title": "Math Puzzle Master", "description": "Solve 5 algebra puzzles", "subject": "math", "xp": 300},
    {"id": 2, "title": "Science Explorer", "description": "Complete a virtual lab experiment", "subject": "science", "xp": 250}
]

def call_together_ai(prompt, model="mistralai/Mixtral-8x7B-Instruct-v0.1",):
    """Call Together AI API for quest generation and assistance"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"AI Error: {response.status_code}"
    except Exception as e:
        logging.error(f"Together AI API error: {e}")
        return "AI service temporarily unavailable. Please try again later."

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/switch_role', methods=['POST'])
def switch_role():
    """Switch between student and teacher roles"""
    new_role = request.form.get('role', 'student')
    session['role'] = new_role
    return redirect(url_for('dashboard'))

@app.route('/api/subjects')
def get_subjects():
    """Get all subjects"""
    return jsonify(SUBJECTS)

@app.route('/api/quests/<subject>')
def get_quests(subject):
    """Get quests for a specific subject"""
    return jsonify(QUESTS.get(subject, []))

@app.route('/api/assignments')
def get_assignments():
    """Get all assignments"""
    return jsonify(ASSIGNMENTS)

@app.route('/api/weekly_challenges')
def get_weekly_challenges():
    """Get weekly challenges"""
    return jsonify(WEEKLY_CHALLENGES)

@app.route('/api/complete_quest', methods=['POST'])
def complete_quest():
    """Mark a quest as completed and award XP"""
    quest_id = request.json.get('quest_id')
    subject = request.json.get('subject')
    xp_reward = request.json.get('xp', 0)
    
    # Add to completed quests
    completed_quests = session.get('completed_quests', [])
    quest_key = f"{subject}_{quest_id}"
    
    if quest_key not in completed_quests:
        completed_quests.append(quest_key)
        session['completed_quests'] = completed_quests
        
        # Award XP
        current_xp = session.get('user_xp', 0)
        new_xp = current_xp + xp_reward
        session['user_xp'] = new_xp
        
        # Calculate level (every 500 XP = 1 level)
        new_level = (new_xp // 500) + 1
        session['user_level'] = new_level
        
        return jsonify({
            "success": True, 
            "new_xp": new_xp, 
            "new_level": new_level,
            "message": f"Quest completed! +{xp_reward} XP"
        })
    
    return jsonify({"success": False, "message": "Quest already completed"})

@app.route('/api/generate_quest', methods=['POST'])
def generate_quest():
    """Generate a new quest using Together AI"""
    topic = request.json.get('topic', '')
    subject = request.json.get('subject', '')
    
    prompt = f"""
    Create a 3-part educational quest for the topic "{topic}" in {subject}. 
    Format your response as a JSON object with this structure:
    {{
        "title": "Quest Title",
        "description": "Brief description",
        "parts": [
            {{"name": "Learn", "description": "Learning objective", "content": "What students will learn"}},
            {{"name": "Practice", "description": "Practice activity", "content": "Hands-on practice description"}},
            {{"name": "Quiz", "description": "Assessment", "content": "Quiz questions or assessment method"}}
        ],
        "xp_reward": 150
    }}
    
    Make it engaging and age-appropriate for middle/high school students.
    """
    
    ai_response = call_together_ai(prompt)
    
    try:
        # Try to extract JSON from AI response
        import re
        json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
        if json_match:
            quest_data = json.loads(json_match.group())
            return jsonify({"success": True, "quest": quest_data})
        else:
            # Fallback if JSON parsing fails
            return jsonify({
                "success": True, 
                "quest": {
                    "title": f"AI Quest: {topic}",
                    "description": ai_response[:100] + "...",
                    "parts": [
                        {"name": "Learn", "description": "Study the basics", "content": ai_response[:200]},
                        {"name": "Practice", "description": "Apply knowledge", "content": "Practice exercises"},
                        {"name": "Quiz", "description": "Test understanding", "content": "Assessment questions"}
                    ],
                    "xp_reward": 150
                }
            })
    except Exception as e:
        logging.error(f"Quest generation error: {e}")
        return jsonify({
            "success": False, 
            "error": "Failed to generate quest. Please try again."
        })

@app.route('/api/classbot', methods=['POST'])
def classbot_help():
    """ClassBot AI assistant for topic help"""
    question = request.json.get('question', '')
    subject = request.json.get('subject', '')
    
    prompt = f"""
    You are ClassBot, a friendly AI tutor. A student is asking about {subject}: "{question}"
    
    Provide a helpful, encouraging, and educational response. Keep it concise but informative.
    Use simple language appropriate for middle/high school students.
    If possible, include a quick example or analogy to help explain the concept.
    """
    
    ai_response = call_together_ai(prompt)
    
    return jsonify({
        "success": True,
        "response": ai_response,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/reflection', methods=['POST'])
def quest_reflection():
    """Generate AI feedback for quest reflections"""
    learned = request.json.get('learned', '')
    challenging = request.json.get('challenging', '')
    
    prompt = f"""
    A student has completed a quest and reflected:
    - What they learned: "{learned}"
    - What was challenging: "{challenging}"
    
    Provide encouraging, motivational feedback as their AI mentor. 
    Acknowledge their learning, offer tips for the challenges, and motivate them to continue.
    Keep it positive, personal, and under 100 words.
    """
    
    ai_response = call_together_ai(prompt)
    
    return jsonify({
        "success": True,
        "feedback": ai_response
    })

@app.route('/api/user_stats')
def get_user_stats():
    """Get current user statistics"""
    return jsonify({
        "xp": session.get('user_xp', 0),
        "level": session.get('user_level', 1),
        "completed_quests": len(session.get('completed_quests', [])),
        "role": session.get('role', 'student')
    })

@app.route('/api/submit_assignment', methods=['POST'])
def submit_assignment():
    """Submit an assignment"""
    assignment_id = request.json.get('assignment_id')
    
    # In a real app, this would update the database
    for assignment in ASSIGNMENTS:
        if assignment['id'] == assignment_id:
            assignment['status'] = 'submitted'
            
            # Award XP for submission
            current_xp = session.get('user_xp', 0)
            new_xp = current_xp + 75  # XP for submitting assignment
            session['user_xp'] = new_xp
            
            return jsonify({
                "success": True,
                "message": "Assignment submitted successfully! +75 XP",
                "new_xp": new_xp
            })
    
    return jsonify({"success": False, "message": "Assignment not found"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
