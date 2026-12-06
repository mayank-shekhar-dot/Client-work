import os
import json
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "academic_platform_secret_key")

# Initialize Together AI client
together_api_key = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
if together_api_key:
    together_client = together.Together(api_key=together_api_key)
else:
    together_client = None
    logging.warning("Together AI API key not found. AI features will be disabled.")

# Data storage (in production, this would be a database)
DATA_FILE = "academic_data.json"

def load_data():
    """Load data from JSON file"""
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "subjects": [],
            "assignments": [],
            "grades": [],
            "notes": [],
            "study_sessions": [],
            "habits": []
        }

def save_data(data):
    """Save data to JSON file"""
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/subjects', methods=['GET', 'POST'])
def subjects():
    """Handle subjects CRUD operations"""
    data = load_data()
    
    if request.method == 'POST':
        subject_data = request.json
        subject = {
            "id": len(data["subjects"]) + 1,
            "name": subject_data["name"],
            "code": subject_data["code"],
            "credits": subject_data["credits"],
            "created_at": datetime.now().isoformat()
        }
        data["subjects"].append(subject)
        save_data(data)
        return jsonify(subject)
    
    return jsonify(data["subjects"])

@app.route('/api/assignments', methods=['GET', 'POST'])
def assignments():
    """Handle assignments CRUD operations"""
    data = load_data()
    
    if request.method == 'POST':
        assignment_data = request.json
        assignment = {
            "id": len(data["assignments"]) + 1,
            "title": assignment_data["title"],
            "subject": assignment_data["subject"],
            "due_date": assignment_data["due_date"],
            "description": assignment_data.get("description", ""),
            "completed": False,
            "created_at": datetime.now().isoformat()
        }
        data["assignments"].append(assignment)
        save_data(data)
        return jsonify(assignment)
    
    return jsonify(data["assignments"])

@app.route('/api/assignments/<int:assignment_id>/complete', methods=['PUT'])
def complete_assignment(assignment_id):
    """Mark assignment as complete"""
    data = load_data()
    
    for assignment in data["assignments"]:
        if assignment["id"] == assignment_id:
            assignment["completed"] = True
            assignment["completed_at"] = datetime.now().isoformat()
            save_data(data)
            return jsonify(assignment)
    
    return jsonify({"error": "Assignment not found"}), 404

@app.route('/api/grades', methods=['GET', 'POST'])
def grades():
    """Handle grades CRUD operations"""
    data = load_data()
    
    if request.method == 'POST':
        grade_data = request.json
        grade = {
            "id": len(data["grades"]) + 1,
            "subject": grade_data["subject"],
            "assignment_name": grade_data["assignment_name"],
            "score": float(grade_data["score"]),
            "max_score": float(grade_data["max_score"]),
            "weight": float(grade_data.get("weight", 1.0)),
            "date": grade_data.get("date", datetime.now().isoformat())
        }
        data["grades"].append(grade)
        save_data(data)
        return jsonify(grade)
    
    return jsonify(data["grades"])

@app.route('/api/gpa')
def calculate_gpa():
    """Calculate GPA/CGPA"""
    data = load_data()
    subjects = {s["name"]: s["credits"] for s in data["subjects"]}
    
    # Group grades by subject
    subject_grades = {}
    for grade in data["grades"]:
        subject = grade["subject"]
        if subject not in subject_grades:
            subject_grades[subject] = []
        subject_grades[subject].append(grade)
    
    # Calculate weighted average for each subject
    subject_gpas = {}
    total_credits = 0
    weighted_sum = 0
    
    for subject, grades_list in subject_grades.items():
        if subject in subjects:
            # Calculate weighted average for this subject
            total_weighted_score = sum(g["score"] * g["weight"] for g in grades_list)
            total_weight = sum(g["weight"] for g in grades_list)
            
            if total_weight > 0:
                subject_avg = (total_weighted_score / total_weight) / 100 * 4.0  # Convert to 4.0 scale
                subject_gpas[subject] = subject_avg
                
                credits = subjects[subject]
                weighted_sum += subject_avg * credits
                total_credits += credits
    
    gpa = weighted_sum / total_credits if total_credits > 0 else 0
    
    return jsonify({
        "gpa": round(gpa, 2),
        "subject_gpas": {k: round(v, 2) for k, v in subject_gpas.items()},
        "total_credits": total_credits
    })

@app.route('/api/notes', methods=['GET', 'POST'])
def notes():
    """Handle notes CRUD operations"""
    data = load_data()
    
    if request.method == 'POST':
        note_data = request.json
        note = {
            "id": len(data["notes"]) + 1,
            "title": note_data["title"],
            "content": note_data["content"],
            "subject": note_data["subject"],
            "tags": note_data.get("tags", []),
            "created_at": datetime.now().isoformat()
        }
        data["notes"].append(note)
        save_data(data)
        return jsonify(note)
    
    return jsonify(data["notes"])

@app.route('/api/study-sessions', methods=['GET', 'POST'])
def study_sessions():
    """Handle study sessions for Pomodoro timer"""
    data = load_data()
    
    if request.method == 'POST':
        session_data = request.json
        study_session = {
            "id": len(data["study_sessions"]) + 1,
            "subject": session_data["subject"],
            "duration": session_data["duration"],
            "type": session_data.get("type", "study"),  # study, break
            "completed": session_data.get("completed", True),
            "date": datetime.now().isoformat()
        }
        data["study_sessions"].append(study_session)
        save_data(data)
        return jsonify(study_session)
    
    return jsonify(data["study_sessions"])

@app.route('/api/ai/study-suggestions', methods=['POST'])
def ai_study_suggestions():
    """Get AI-powered study suggestions"""
    if not together_client:
        return jsonify({"error": "AI service unavailable"}), 503
    
    try:
        request_data = request.json
        subject = request_data.get("subject", "")
        current_grade = request_data.get("current_grade", 0)
        weak_areas = request_data.get("weak_areas", [])
        
        prompt = f"""As an academic advisor, provide study suggestions for a student in {subject}. 
        Current grade: {current_grade}%
        Weak areas: {', '.join(weak_areas) if weak_areas else 'General improvement needed'}
        
        Please provide:
        1. Specific topics to focus on
        2. Study strategies
        3. Resource recommendations
        4. Time allocation suggestions
        
        Keep suggestions practical and actionable."""
        
        response = together_client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.7
        )
        
        suggestions = response.choices[0].message.content
        
        return jsonify({
            "suggestions": suggestions,
            "subject": subject,
            "generated_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"AI suggestion error: {str(e)}")
        return jsonify({"error": "Failed to generate suggestions"}), 500

@app.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    """Academic chatbot for homework help"""
    if not together_client:
        return jsonify({"error": "AI service unavailable"}), 503
    
    try:
        request_data = request.json
        question = request_data.get("question", "")
        mode = request_data.get("mode", "explain")  # explain, solve, guide
        
        mode_prompts = {
            "explain": "Explain this concept clearly with examples:",
            "solve": "Solve this step-by-step:",
            "guide": "Guide me through understanding this:"
        }
        
        prompt = f"""{mode_prompts.get(mode, mode_prompts['explain'])} {question}
        
        Please provide a clear, educational response appropriate for a student. 
        Break down complex concepts into understandable parts."""
        
        response = together_client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7
        )
        
        answer = response.choices[0].message.content
        
        return jsonify({
            "answer": answer,
            "question": question,
            "mode": mode,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"AI chat error: {str(e)}")
        return jsonify({"error": "Failed to get AI response"}), 500

@app.route('/api/analytics/progress')
def progress_analytics():
    """Get progress analytics for dashboard"""
    data = load_data()
    
    # Calculate grade trends
    grade_trends = {}
    for grade in data["grades"]:
        subject = grade["subject"]
        if subject not in grade_trends:
            grade_trends[subject] = []
        
        percentage = (grade["score"] / grade["max_score"]) * 100
        grade_trends[subject].append({
            "date": grade["date"][:10],  # Extract date part
            "percentage": round(percentage, 1),
            "assignment": grade["assignment_name"]
        })
    
    # Sort by date
    for subject in grade_trends:
        grade_trends[subject].sort(key=lambda x: x["date"])
    
    # Calculate assignment completion rate
    total_assignments = len(data["assignments"])
    completed_assignments = len([a for a in data["assignments"] if a["completed"]])
    completion_rate = (completed_assignments / total_assignments * 100) if total_assignments > 0 else 0
    
    # Recent study sessions
    recent_sessions = sorted(data["study_sessions"], 
                           key=lambda x: x["date"], reverse=True)[:10]
    
    return jsonify({
        "grade_trends": grade_trends,
        "completion_rate": round(completion_rate, 1),
        "total_assignments": total_assignments,
        "completed_assignments": completed_assignments,
        "recent_study_sessions": recent_sessions,
        "total_study_time": sum(s["duration"] for s in data["study_sessions"])
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
