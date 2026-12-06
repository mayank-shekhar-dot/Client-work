import os
import logging
import json
import requests
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix


# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "logicpulse-dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_message="You are LogicPulse, an AI assistant focused on logical reasoning and problem-solving."):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return {
            "success": True,
            "content": result["choices"][0]["message"]["content"],
            "usage": result.get("usage", {})
        }
        
    except requests.exceptions.Timeout:
        logger.error("Together AI API timeout")
        return {"success": False, "error": "Request timed out. Please try again."}
    except requests.exceptions.RequestException as e:
        logger.error(f"Together AI API error: {e}")
        return {"success": False, "error": "AI service temporarily unavailable. Please try again later."}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"success": False, "error": "An unexpected error occurred. Please try again."}

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')


@app.route('/api/step-reasoning', methods=['POST'])
def step_reasoning():
    """Step-by-Step Reasoning AI endpoint"""
    data = request.get_json()
    problem = data.get('problem', '')
    
    if not problem.strip():
        return jsonify({"success": False, "error": "Please provide a problem to solve."})
    
    system_message = """You are LogicPulse, a step-by-step reasoning AI. Break down problems into clear, numbered logical steps. 
    Focus on mathematical, scientific, coding, or decision-making problems. Always provide:
    1. Clear step-by-step breakdown
    2. Logical reasoning for each step
    3. Final conclusion or answer
    Format your response with numbered steps and clear explanations."""
    
    prompt = f"Please solve this problem step by step with clear logical reasoning:\n\n{problem}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/logic-circuit', methods=['POST'])
def logic_circuit():
    """Logic Circuit Synthesizer endpoint"""
    data = request.get_json()
    description = data.get('description', '')
    
    if not description.strip():
        return jsonify({"success": False, "error": "Please provide a logic circuit description."})
    
    system_message = """You are a digital logic expert. Convert text descriptions into digital logic circuits using basic gates (AND, OR, NOT, NAND, NOR, XOR). 
    Provide:
    1. Circuit description with gate connections
    2. Truth table for all inputs/outputs
    3. Boolean expression
    4. Step-by-step explanation of logic flow
    Format your response clearly with sections for each component."""
    
    prompt = f"Convert this description into a digital logic circuit with gates, truth table, and explanation:\n\n{description}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/debug-code', methods=['POST'])
def debug_code():
    """Code Logic Debugger endpoint"""
    data = request.get_json()
    code = data.get('code', '')
    language = data.get('language', 'python')
    
    if not code.strip():
        return jsonify({"success": False, "error": "Please provide code to debug."})
    
    system_message = f"""You are a code debugging expert specializing in logical errors. Analyze {language} code and:
    1. Identify logical flaws and bugs
    2. Explain the reasoning behind each issue
    3. Provide corrected code with detailed comments
    4. Suggest best practices and improvements
    Focus on logic errors, not just syntax issues."""
    
    prompt = f"Debug this {language} code, identify logical flaws, and provide improved version with explanations:\n\n```{language}\n{code}\n```"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/flowchart', methods=['POST'])
def flowchart():
    """Flowchart Generator endpoint"""
    data = request.get_json()
    process = data.get('process', '')
    
    if not process.strip():
        return jsonify({"success": False, "error": "Please provide a process to convert to flowchart."})
    
    system_message = """You are a process visualization expert. Convert descriptions into flowchart-style step lists with decision points.
    Use standard flowchart symbols and provide:
    1. Start/End points
    2. Process steps (rectangles)
    3. Decision points (diamonds)
    4. Flow directions
    5. Clear step-by-step breakdown
    Format as a structured list with symbols and connections."""
    
    prompt = f"Convert this process into a detailed flowchart with decision points and flow directions:\n\n{process}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/if-then-logic', methods=['POST'])
def if_then_logic():
    """If-Then Logic Builder endpoint"""
    data = request.get_json()
    topic = data.get('topic', '')
    
    if not topic.strip():
        return jsonify({"success": False, "error": "Please provide a topic for logic building."})
    
    system_message = """You are a conditional logic expert. Build comprehensive if-then rule systems with nested conditions.
    Create:
    1. Primary conditions and actions
    2. Nested sub-conditions
    3. Exception handling rules
    4. Edge case considerations
    5. Complete rule hierarchy
    Format as structured if-then-else statements with clear logic flow."""
    
    prompt = f"Build a comprehensive if-then logic system for this topic with nested conditions and edge cases:\n\n{topic}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/pseudocode', methods=['POST'])
def pseudocode():
    """Pseudocode Generator endpoint"""
    data = request.get_json()
    task = data.get('task', '')
    
    if not task.strip():
        return jsonify({"success": False, "error": "Please provide a task to convert to pseudocode."})
    
    system_message = """You are a pseudocode expert. Convert natural language tasks into structured pseudocode with:
    1. Clear algorithm steps
    2. Variable declarations
    3. Control structures (loops, conditions)
    4. Function definitions
    5. Detailed comments explaining logic
    Use standard pseudocode conventions and maintain logical flow."""
    
    prompt = f"Convert this task into detailed pseudocode with clear steps and comments:\n\n{task}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/logic-to-code', methods=['POST'])
def logic_to_code():
    """Logic-to-Code Converter endpoint"""
    data = request.get_json()
    logic = data.get('logic', '')
    language = data.get('language', 'python')
    
    if not logic.strip():
        return jsonify({"success": False, "error": "Please provide logical statements to convert."})
    
    system_message = f"""You are a code generation expert. Convert logical statements into executable {language} code with:
    1. Proper syntax and structure
    2. Clear variable names
    3. Comprehensive comments
    4. Error handling
    5. Best practices for {language}
    Ensure the code is production-ready and well-documented."""
    
    prompt = f"Convert these logical statements into clean, executable {language} code with comments and error handling:\n\n{logic}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/quiz-generator', methods=['POST'])
def quiz_generator():
    """Reasoning Quiz Generator endpoint"""
    data = request.get_json()
    topic = data.get('topic', 'general logic')
    difficulty = data.get('difficulty', 'medium')
    count = data.get('count', 5)
    
    system_message = f"""You are a logic puzzle creator. Generate {difficulty} difficulty reasoning quizzes with:
    1. Clear problem statements
    2. Multiple choice or open-ended questions
    3. Detailed explanations for answers
    4. Logical reasoning required to solve
    5. Progressive difficulty within the set
    Create engaging brain teasers that test logical thinking."""
    
    prompt = f"Generate {count} {difficulty} difficulty logic reasoning questions about {topic}. Include questions, answer choices, and detailed explanations."
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/truth-table', methods=['POST'])
def truth_table():
    """Truth Table Generator endpoint"""
    data = request.get_json()
    expression = data.get('expression', '')
    
    if not expression.strip():
        return jsonify({"success": False, "error": "Please provide a boolean expression."})
    
    system_message = """You are a boolean logic expert. Generate complete truth tables for boolean expressions with:
    1. All possible input combinations
    2. Step-by-step evaluation
    3. Final output column
    4. Clear formatting
    5. Explanation of the logic
    Support standard boolean operators (AND, OR, NOT, XOR, NAND, NOR)."""
    
    prompt = f"Generate a complete truth table for this boolean expression with step-by-step evaluation:\n\n{expression}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/boolean-simplify', methods=['POST'])
def boolean_simplify():
    """Boolean Expression Simplifier endpoint"""
    data = request.get_json()
    expression = data.get('expression', '')
    
    if not expression.strip():
        return jsonify({"success": False, "error": "Please provide a boolean expression to simplify."})
    
    system_message = """You are a boolean algebra expert. Simplify boolean expressions using:
    1. Boolean algebra laws (De Morgan's, distributive, etc.)
    2. Step-by-step simplification process
    3. Karnaugh map analysis if applicable
    4. Final simplified form
    5. Verification with truth tables
    Show all steps and explain the reasoning."""
    
    prompt = f"Simplify this boolean expression step by step using boolean algebra laws:\n\n{expression}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.route('/api/eli5-mode', methods=['POST'])
def eli5_mode():
    """ELI5 Mode endpoint"""
    data = request.get_json()
    concept = data.get('concept', '')
    
    if not concept.strip():
        return jsonify({"success": False, "error": "Please provide a concept to explain."})
    
    system_message = """You are an expert at explaining complex concepts in ultra-simple language for beginners (Explain Like I'm 5).
    Use:
    1. Simple everyday analogies
    2. No technical jargon
    3. Step-by-step breakdown
    4. Relatable examples
    5. Encouraging tone
    Make complex logic and algorithms understandable for anyone."""
    
    prompt = f"Explain this concept in ultra-simple language that a 5-year-old could understand, using analogies and simple examples:\n\n{concept}"
    
    result = call_together_ai(prompt, system_message)
    return jsonify(result)

@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({"success": False, "error": "Internal server error occurred"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
