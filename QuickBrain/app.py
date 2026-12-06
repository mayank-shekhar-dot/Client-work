import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "quickbrain-dev-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, max_tokens=500):
    """Call Together AI API with the given prompt"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mistral-7B-Instruct-v0.1",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return f"Error: Unable to generate content. Please check your API key and try again."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return "Error: Something went wrong. Please try again."

@app.route('/')
def serve_frontend():
    """Serve the main frontend HTML file"""
    return send_from_directory('templates', 'index.html')
@app.route('/api/puzzle', methods=['POST'])
def generate_puzzle():
    """Generate a logic puzzle using Together AI"""
    data = request.get_json()
    user_request = data.get('request', '')
    
    if not user_request:
        return jsonify({'error': 'Please provide a puzzle request'}), 400
    
    prompt = f"""Create a challenging logic puzzle based on this request: "{user_request}"

Please format your response as follows:
PUZZLE: [Describe the puzzle clearly with all necessary information]
SOLUTION: [Provide the step-by-step solution with reasoning]

Make it engaging and mentally stimulating. The puzzle should require logical thinking and problem-solving skills."""
    
    result = call_together_ai(prompt, max_tokens=600)
    return jsonify({'response': result})

@app.route('/api/logicbot', methods=['POST'])
def logicbot():
    """Handle LogicBot reasoning questions"""
    data = request.get_json()
    question = data.get('question', '')
    
    if not question:
        return jsonify({'error': 'Please provide a question'}), 400
    
    prompt = f"""You are LogicBot, an AI assistant specialized in logical reasoning and problem-solving. 
    
Question: {question}

Please provide a clear, step-by-step logical analysis with reasoning. Explain your thought process and any assumptions you make. Be thorough but concise."""
    
    result = call_together_ai(prompt, max_tokens=400)
    return jsonify({'response': result})

@app.route('/api/speed-challenge', methods=['POST'])
def speed_challenge():
    """Generate speed challenge questions"""
    data = request.get_json()
    difficulty = data.get('difficulty', 'medium')
    
    prompt = f"""Generate a quick mental math or logic challenge for a speed test. 
    Difficulty: {difficulty}
    
    Create a problem that can be solved in 10-30 seconds. Include:
    QUESTION: [The challenge question]
    ANSWER: [The correct answer]
    EXPLANATION: [Brief explanation of the solution]
    
    Make it suitable for brain training and speed testing."""
    
    result = call_together_ai(prompt, max_tokens=300)
    return jsonify({'response': result})

@app.route('/api/memory-booster', methods=['POST'])
def memory_booster():
    """Generate memory training exercises"""
    data = request.get_json()
    exercise_type = data.get('type', 'sequence')
    
    prompt = f"""Create a memory training exercise of type: {exercise_type}
    
    Generate a memory challenge that helps improve:
    - Working memory
    - Pattern recognition
    - Information retention
    
    Format:
    EXERCISE: [Describe the memory task]
    SEQUENCE/PATTERN: [What to remember]
    INSTRUCTIONS: [How to complete the exercise]
    
    Make it progressively challenging and engaging."""
    
    result = call_together_ai(prompt, max_tokens=400)
    return jsonify({'response': result})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
