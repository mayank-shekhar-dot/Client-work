import os
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_BASE = "https://api.together.xyz/v1"

TOGETHER_MODELS = {
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf",
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1"
}

# In-memory storage for user progress (in production, use a database)
user_progress = {
    "xp": 0,
    "level": 1,
    "badges": [],
    "completed_lessons": [],
    "streak": 0
}

# Code snippets library
code_snippets = {
    "python": {
        "hello_world": "print('Hello, World!')",
        "for_loop": "for i in range(5):\n    print(i)",
        "function": "def greet(name):\n    return f'Hello, {name}!'",
        "list_comprehension": "squares = [x**2 for x in range(10)]",
        "file_read": "with open('file.txt', 'r') as f:\n    content = f.read()"
    },
    "javascript": {
        "hello_world": "console.log('Hello, World!');",
        "for_loop": "for(let i = 0; i < 5; i++) {\n    console.log(i);\n}",
        "function": "function greet(name) {\n    return `Hello, ${name}!`;\n}",
        "array_methods": "const numbers = [1, 2, 3, 4, 5];\nconst doubled = numbers.map(x => x * 2);",
        "async_await": "async function fetchData() {\n    const response = await fetch('/api/data');\n    return await response.json();\n}"
    },
    "cpp": {
        "hello_world": "#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << \"Hello, World!\" << endl;\n    return 0;\n}",
        "for_loop": "for(int i = 0; i < 5; i++) {\n    cout << i << endl;\n}",
        "function": "int add(int a, int b) {\n    return a + b;\n}",
        "vector": "#include <vector>\nvector<int> numbers = {1, 2, 3, 4, 5};"
    }
}

# Lesson modules
lessons = {
    "python_basics": {
        "title": "Python Basics",
        "description": "Learn fundamental Python concepts",
        "lessons": [
            {
                "id": "variables",
                "title": "Variables and Data Types",
                "content": "Learn about variables, strings, numbers, and booleans in Python.",
                "code_challenge": "# Create a variable called 'name' with your name\n# Create a variable called 'age' with your age\n# Print both variables\n\n# Your code here:",
                "solution": "name = 'Alice'\nage = 25\nprint(f'Name: {name}, Age: {age}')"
            },
            {
                "id": "loops",
                "title": "Loops and Iteration",
                "content": "Master for loops and while loops in Python.",
                "code_challenge": "# Write a for loop that prints numbers from 1 to 10\n\n# Your code here:",
                "solution": "for i in range(1, 11):\n    print(i)"
            }
        ]
    },
    "javascript_basics": {
        "title": "JavaScript Basics",
        "description": "Learn fundamental JavaScript concepts",
        "lessons": [
            {
                "id": "variables",
                "title": "Variables and Functions",
                "content": "Learn about let, const, and function declarations.",
                "code_challenge": "// Create a function that takes a name and returns a greeting\n// Call the function with your name\n\n// Your code here:",
                "solution": "function greet(name) {\n    return `Hello, ${name}!`;\n}\n\nconsole.log(greet('Alice'));"
            }
        ]
    }
}

def call_together_ai(prompt, model_type="text"):
    """Call Together AI API with the specified model"""
    model = TOGETHER_MODELS.get(model_type, TOGETHER_MODELS["text"])
    
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1000,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(
            f"{TOGETHER_API_BASE}/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error calling AI: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai-help', methods=['POST'])
def ai_help():
    """Handle AI assistance requests"""
    data = request.json
    question = data.get('question', '')
    code = data.get('code', '')
    help_type = data.get('type', 'general')
    
    if help_type == 'explain':
        prompt = f"Explain this code in simple terms for a beginner:\n\n{code}\n\nQuestion: {question}"
    elif help_type == 'debug':
        prompt = f"Help debug this code. What's wrong and how to fix it?\n\nCode:\n{code}\n\nError/Question: {question}"
    elif help_type == 'improve':
        prompt = f"Suggest improvements for this code:\n\n{code}\n\nFocus on: {question}"
    elif help_type == 'hint':
        prompt = f"Give a helpful hint (not the full solution) for this coding problem:\n\nProblem: {question}\n\nCurrent code:\n{code}"
    else:
        prompt = f"Code: {code}\n\nQuestion: {question}"
    
    # Use code model for code-related questions, text model for general questions
    model_type = "code" if help_type in ['debug', 'improve', 'hint'] else "text"
    response = call_together_ai(prompt, model_type)
    
    return jsonify({"response": response})

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat with AI tutor"""
    data = request.json
    message = data.get('message', '')
    
    prompt = f"""You are a friendly coding tutor. Help the student learn programming concepts step by step.
    Be encouraging and provide clear explanations with examples when needed.
    
    Student message: {message}"""
    
    response = call_together_ai(prompt, "chat")
    return jsonify({"response": response})

@app.route('/api/code-review', methods=['POST'])
def code_review():
    """Review code and provide feedback"""
    data = request.json
    code = data.get('code', '')
    language = data.get('language', 'python')
    
    prompt = f"""Review this {language} code and provide feedback on:
    1. Readability (1-10 score)
    2. Logic correctness (1-10 score)
    3. Optimization (1-10 score)
    4. Specific suggestions for improvement
    
    Code:
    {code}
    
    Provide your response in this format:
    Readability: [score]/10
    Logic: [score]/10
    Optimization: [score]/10
    
    Feedback:
    [detailed feedback and suggestions]
    """
    
    response = call_together_ai(prompt, "code")
    return jsonify({"response": response})

@app.route('/api/snippets/<language>')
def get_snippets(language):
    """Get code snippets for a language"""
    return jsonify(code_snippets.get(language, {}))

@app.route('/api/lessons')
def get_lessons():
    """Get available lessons"""
    return jsonify(lessons)

@app.route('/api/lessons/<lesson_id>')
def get_lesson(lesson_id):
    """Get specific lesson content"""
    for category, lesson_data in lessons.items():
        for lesson in lesson_data.get('lessons', []):
            if lesson['id'] == lesson_id:
                return jsonify(lesson)
    return jsonify({"error": "Lesson not found"}), 404

@app.route('/api/progress')
def get_progress():
    """Get user progress"""
    return jsonify(user_progress)

@app.route('/api/progress', methods=['POST'])
def update_progress():
    """Update user progress"""
    data = request.json
    
    if data.get('action') == 'complete_lesson':
        lesson_id = data.get('lesson_id')
        if lesson_id and lesson_id not in user_progress['completed_lessons']:
            user_progress['completed_lessons'].append(lesson_id)
            user_progress['xp'] += 50
            user_progress['streak'] += 1
            
            # Level up logic
            if user_progress['xp'] >= user_progress['level'] * 100:
                user_progress['level'] += 1
                user_progress['badges'].append(f"Level {user_progress['level']}")
    
    elif data.get('action') == 'add_xp':
        xp_amount = data.get('amount', 10)
        user_progress['xp'] += xp_amount
        
        # Level up logic
        if user_progress['xp'] >= user_progress['level'] * 100:
            user_progress['level'] += 1
            user_progress['badges'].append(f"Level {user_progress['level']}")
    
    return jsonify(user_progress)

@app.route('/api/predict-errors', methods=['POST'])
def predict_errors():
    """Predict potential errors in code"""
    data = request.json
    code = data.get('code', '')
    language = data.get('language', 'python')
    
    prompt = f"""Analyze this {language} code for potential errors or common mistakes that beginners make.
    Provide warnings and suggestions before the user runs the code.
    
    Code:
    {code}
    
    Focus on:
    - Syntax errors
    - Logic errors
    - Common beginner mistakes
    - Best practice violations
    
    Provide specific line numbers if possible and explain what could go wrong.
    """
    
    response = call_together_ai(prompt, "code")
    return jsonify({"predictions": response})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
