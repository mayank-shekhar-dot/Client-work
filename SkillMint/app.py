import os
import json
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, jsonify, send_file, send_from_directory
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import requests
import io
import base64

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "skillmint-dev-key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Skill paths data
SKILL_PATHS = {
    "web-development": {
        "name": "Web Development",
        "description": "Master modern web technologies",
        "icon": "code",
        "color": "#3b82f6",
        "topics": [
            {"name": "HTML & CSS Basics", "duration": "2 weeks", "completed": False},
            {"name": "JavaScript Fundamentals", "duration": "3 weeks", "completed": False},
            {"name": "React/Vue Framework", "duration": "4 weeks", "completed": False},
            {"name": "Backend with Node.js", "duration": "3 weeks", "completed": False},
            {"name": "Database & APIs", "duration": "2 weeks", "completed": False}
        ]
    },
    "design": {
        "name": "Design",
        "description": "Create beautiful user experiences",
        "icon": "palette",
        "color": "#ef4444",
        "topics": [
            {"name": "Design Principles", "duration": "2 weeks", "completed": False},
            {"name": "Color Theory & Typography", "duration": "2 weeks", "completed": False},
            {"name": "UI/UX Design", "duration": "4 weeks", "completed": False},
            {"name": "Figma & Design Tools", "duration": "3 weeks", "completed": False},
            {"name": "Prototyping & Testing", "duration": "2 weeks", "completed": False}
        ]
    },
    "marketing": {
        "name": "Digital Marketing",
        "description": "Grow your online presence",
        "icon": "trending-up",
        "color": "#10b981",
        "topics": [
            {"name": "Marketing Fundamentals", "duration": "2 weeks", "completed": False},
            {"name": "Social Media Marketing", "duration": "3 weeks", "completed": False},
            {"name": "Content Marketing", "duration": "3 weeks", "completed": False},
            {"name": "SEO & Analytics", "duration": "4 weeks", "completed": False},
            {"name": "Paid Advertising", "duration": "2 weeks", "completed": False}
        ]
    },
    "ai-data": {
        "name": "AI & Data Science",
        "description": "Harness the power of data",
        "icon": "cpu",
        "color": "#8b5cf6",
        "topics": [
            {"name": "Python for Data Science", "duration": "3 weeks", "completed": False},
            {"name": "Statistics & Math", "duration": "3 weeks", "completed": False},
            {"name": "Machine Learning", "duration": "5 weeks", "completed": False},
            {"name": "Deep Learning", "duration": "4 weeks", "completed": False},
            {"name": "AI Applications", "duration": "3 weeks", "completed": False}
        ]
    }
}

# Quiz questions for each skill path
QUIZ_QUESTIONS = {
    "web-development": [
        {
            "question": "What does HTML stand for?",
            "options": ["Hyper Text Markup Language", "High Tech Modern Language", "Home Tool Markup Language", "Hyperlink and Text Markup Language"],
            "correct": 0,
            "explanation": "HTML stands for Hyper Text Markup Language, which is the standard markup language for creating web pages."
        },
        {
            "question": "Which CSS property is used to change the text color?",
            "options": ["font-color", "text-color", "color", "foreground-color"],
            "correct": 2,
            "explanation": "The 'color' property in CSS is used to set the color of text content."
        },
        {
            "question": "What is the correct way to declare a variable in JavaScript?",
            "options": ["var myVar;", "variable myVar;", "v myVar;", "declare myVar;"],
            "correct": 0,
            "explanation": "In JavaScript, variables can be declared using 'var', 'let', or 'const' keywords."
        }
    ],
    "design": [
        {
            "question": "What is the golden ratio in design?",
            "options": ["1.414", "1.618", "1.732", "2.0"],
            "correct": 1,
            "explanation": "The golden ratio (φ) is approximately 1.618 and is often used in design for pleasing proportions."
        },
        {
            "question": "Which color model is primarily used for digital displays?",
            "options": ["CMYK", "RGB", "HSV", "LAB"],
            "correct": 1,
            "explanation": "RGB (Red, Green, Blue) is the additive color model used for digital displays and screens."
        }
    ],
    "marketing": [
        {
            "question": "What does SEO stand for?",
            "options": ["Search Engine Optimization", "Social Engagement Online", "Site Enhancement Operations", "Search Efficiency Operations"],
            "correct": 0,
            "explanation": "SEO stands for Search Engine Optimization, which involves optimizing websites to rank higher in search results."
        },
        {
            "question": "What is a conversion rate in digital marketing?",
            "options": ["Website loading speed", "Percentage of visitors who take desired action", "Social media engagement rate", "Email open rate"],
            "correct": 1,
            "explanation": "Conversion rate is the percentage of visitors who complete a desired action on your website."
        }
    ],
    "ai-data": [
        {
            "question": "What is machine learning?",
            "options": ["Programming computers manually", "A subset of AI that learns from data", "Creating physical robots", "Writing algorithms by hand"],
            "correct": 1,
            "explanation": "Machine learning is a subset of artificial intelligence that enables computers to learn and make decisions from data without being explicitly programmed."
        },
        {
            "question": "What is the purpose of training data in machine learning?",
            "options": ["To test the final model", "To teach the algorithm patterns", "To store user information", "To backup the system"],
            "correct": 1,
            "explanation": "Training data is used to teach machine learning algorithms to recognize patterns and make predictions."
        }
    ]
}

# Micro challenges
MICRO_CHALLENGES = [
    {
        "id": "todo-app",
        "title": "Build a To-Do App",
        "description": "Create a simple to-do list application with add, delete, and mark complete functionality",
        "difficulty": "Easy",
        "xp": 100,
        "timeLimit": "1 hour",
        "skills": ["web-development"],
        "hints": ["Use HTML for structure", "Add JavaScript for interactivity", "Style with CSS"]
    },
    {
        "id": "color-palette",
        "title": "Design a Color Palette",
        "description": "Create a harmonious 5-color palette for a modern web application",
        "difficulty": "Medium",
        "xp": 150,
        "timeLimit": "45 minutes",
        "skills": ["design"],
        "hints": ["Consider color theory", "Think about accessibility", "Use online tools for inspiration"]
    },
    {
        "id": "landing-page",
        "title": "Marketing Landing Page",
        "description": "Design a conversion-focused landing page for a fictional product",
        "difficulty": "Medium",
        "xp": 200,
        "timeLimit": "2 hours",
        "skills": ["marketing", "design"],
        "hints": ["Focus on clear value proposition", "Include call-to-action buttons", "Make it mobile-friendly"]
    },
    {
        "id": "data-visualization",
        "title": "Create a Data Chart",
        "description": "Build an interactive chart displaying sample sales data",
        "difficulty": "Hard",
        "xp": 250,
        "timeLimit": "90 minutes",
        "skills": ["ai-data", "web-development"],
        "hints": ["Use Chart.js or D3.js", "Make it interactive", "Include multiple data series"]
    }
]

def call_together_ai(messages, model="mistralai/Mixtral-8x7B-Instruct-v0.1",):
    """Call Together AI API"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": messages,
        "max_tokens": 512,
        "temperature": 0.7,
        "top_p": 0.7,
        "top_k": 50,
        "repetition_penalty": 1,
        "stop": ["<|eot_id|>"],
        "stream": False
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logging.error(f"Together AI API error: {e}")
        return None

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/skill-paths')
def get_skill_paths():
    """Get all skill paths"""
    return jsonify(SKILL_PATHS)

@app.route('/api/quiz/<path_id>')
def get_quiz(path_id):
    """Get quiz questions for a skill path"""
    questions = QUIZ_QUESTIONS.get(path_id, [])
    # Remove correct answers and explanations from response
    quiz_data = []
    for q in questions:
        quiz_data.append({
            'question': q['question'],
            'options': q['options']
        })
    return jsonify(quiz_data)

@app.route('/api/quiz/<path_id>/submit', methods=['POST'])
def submit_quiz(path_id):
    """Submit quiz answers and get results"""
    answers = request.json.get('answers', [])
    questions = QUIZ_QUESTIONS.get(path_id, [])
    
    results = []
    score = 0
    
    for i, answer in enumerate(answers):
        if i < len(questions):
            correct = questions[i]['correct'] == answer
            if correct:
                score += 1
            
            results.append({
                'question': questions[i]['question'],
                'your_answer': questions[i]['options'][answer] if answer < len(questions[i]['options']) else 'No answer',
                'correct_answer': questions[i]['options'][questions[i]['correct']],
                'correct': correct,
                'explanation': questions[i]['explanation']
            })
    
    return jsonify({
        'score': score,
        'total': len(questions),
        'percentage': round((score / len(questions)) * 100) if questions else 0,
        'results': results
    })

@app.route('/api/challenges')
def get_challenges():
    """Get micro challenges"""
    return jsonify(MICRO_CHALLENGES)

@app.route('/api/ai-mentor', methods=['POST'])
def ai_mentor():
    """AI Mentor chat endpoint"""
    user_message = request.json.get('message', '')
    context = request.json.get('context', '')
    
    # Create system message based on context
    system_message = """You are SkillMint AI Mentor, a helpful assistant for skill development. 
    You help users learn new skills, provide project ideas, give feedback on learning plans, 
    and answer questions about web development, design, marketing, and AI/data science.
    Keep responses concise, practical, and encouraging. Provide actionable advice."""
    
    if context:
        system_message += f"\n\nContext: The user is currently working on {context}."
    
    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message}
    ]
    
    response = call_together_ai(messages)
    
    if response and 'choices' in response:
        ai_response = response['choices'][0]['message']['content']
        return jsonify({'response': ai_response})
    else:
        return jsonify({'response': 'Sorry, I encountered an error. Please try again later.'})

@app.route('/api/ai-mentor/project-ideas', methods=['POST'])
def get_project_ideas():
    """Get AI-generated project ideas"""
    skill_path = request.json.get('skillPath', '')
    level = request.json.get('level', 'beginner')
    
    prompt = f"""Generate 3 practical project ideas for someone learning {skill_path} at {level} level. 
    For each project, provide:
    1. Project name
    2. Brief description (2-3 sentences)
    3. Key skills practiced
    4. Estimated time to complete
    
    Format as a numbered list. Keep it concise and actionable."""
    
    messages = [
        {"role": "system", "content": "You are a skilled mentor providing practical project ideas for skill development."},
        {"role": "user", "content": prompt}
    ]
    
    response = call_together_ai(messages)
    
    if response and 'choices' in response:
        ai_response = response['choices'][0]['message']['content']
        return jsonify({'ideas': ai_response})
    else:
        return jsonify({'ideas': 'Unable to generate project ideas at the moment. Please try again.'})

@app.route('/api/resume-analyzer', methods=['POST'])
def analyze_resume():
    """Analyze resume and suggest skill improvements"""
    resume_text = request.json.get('resume', '')
    
    prompt = f"""Analyze this resume and suggest 5 specific skills the person should add or improve to make them more competitive:

Resume: {resume_text}

Provide suggestions in this format:
1. Skill Name - Why it's important and how to learn it
2. Skill Name - Why it's important and how to learn it
(etc.)

Focus on technical skills, soft skills, and industry-relevant competencies."""
    
    messages = [
        {"role": "system", "content": "You are a career advisor analyzing resumes to suggest skill improvements."},
        {"role": "user", "content": prompt}
    ]
    
    response = call_together_ai(messages)
    
    if response and 'choices' in response:
        ai_response = response['choices'][0]['message']['content']
        return jsonify({'suggestions': ai_response})
    else:
        return jsonify({'suggestions': 'Unable to analyze resume at the moment. Please try again.'})

@app.route('/api/certificate/generate', methods=['POST'])
def generate_certificate():
    """Generate PDF certificate"""
    data = request.json
    name = data.get('name', 'Student')
    skill_path = data.get('skillPath', 'Unknown Skill')
    completion_date = data.get('date', datetime.now().strftime('%B %d, %Y'))
    
    # Create PDF in memory
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Certificate title style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        spaceAfter=30,
        alignment=1,  # Center alignment
        textColor=colors.HexColor('#2563eb')
    )
    
    # Certificate content style
    content_style = ParagraphStyle(
        'CustomContent',
        parent=styles['Normal'],
        fontSize=16,
        spaceAfter=20,
        alignment=1,  # Center alignment
    )
    
    # Name style
    name_style = ParagraphStyle(
        'CustomName',
        parent=styles['Heading2'],
        fontSize=24,
        spaceAfter=20,
        alignment=1,  # Center alignment
        textColor=colors.HexColor('#1f2937')
    )
    
    # Add certificate content
    story.append(Spacer(1, 50))
    story.append(Paragraph("🌱 SkillMint Certificate", title_style))
    story.append(Spacer(1, 30))
    story.append(Paragraph("This certificate is awarded to", content_style))
    story.append(Spacer(1, 20))
    story.append(Paragraph(f"<b>{name}</b>", name_style))
    story.append(Spacer(1, 30))
    story.append(Paragraph(f"For successfully completing the <b>{skill_path}</b> learning path", content_style))
    story.append(Spacer(1, 50))
    story.append(Paragraph(f"Completed on {completion_date}", content_style))
    story.append(Spacer(1, 30))
    story.append(Paragraph("Fresh Skills. Smart Tools. Real Growth.", content_style))
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'skillmint_certificate_{skill_path.lower().replace(" ", "_")}.pdf',
        mimetype='application/pdf'
    )

@app.route('/api/cross-skill-recommendations', methods=['POST'])
def get_cross_skill_recommendations():
    """Get AI recommendations for related skills"""
    current_skills = request.json.get('skills', [])
    
    prompt = f"""Based on these current skills: {', '.join(current_skills)}, 
    recommend 3 related skills or learning paths that would complement them well.
    
    For each recommendation, explain:
    1. The skill/path name
    2. Why it complements their current skills
    3. How it could benefit their career
    
    Keep it concise and practical."""
    
    messages = [
        {"role": "system", "content": "You are a skill development advisor helping users find complementary skills to learn."},
        {"role": "user", "content": prompt}
    ]
    
    response = call_together_ai(messages)
    
    if response and 'choices' in response:
        ai_response = response['choices'][0]['message']['content']
        return jsonify({'recommendations': ai_response})
    else:
        return jsonify({'recommendations': 'Unable to generate recommendations at the moment.'})

if __name__ == '__main__':
    logging.info("Starting SkillMint application...")
    app.run(host='0.0.0.0', port=5000, debug=True)
