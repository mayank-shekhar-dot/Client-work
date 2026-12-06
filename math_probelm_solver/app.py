import os
import json
import base64
import io
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for
import sympy as sp
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon
from openai import OpenAI

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "math-solver-secret-key")

# Initialize OpenAI client
OPENAI_API_KEY = os.environ.get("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")
if OPENAI_API_KEY:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
else:
    openai_client = None
    logging.warning("OPENAI_API_KEY not found in environment variables")

def solve_algebraic_equation(equation_str):
    """Solve algebraic equations using SymPy"""
    try:
        # Parse the equation
        equation_str = equation_str.replace('=', '-(') + ')'
        x = sp.Symbol('x')
        y = sp.Symbol('y')
        
        # Try to parse as expression
        expr = sp.sympify(equation_str)
        solutions = sp.solve(expr, x)
        
        steps = []
        steps.append(f"Original equation: {equation_str.replace('-(', '=').replace(')', '')}")
        steps.append(f"Rearranged: {expr} = 0")
        
        if solutions:
            steps.append(f"Solutions: {solutions}")
            return {
                'success': True,
                'solutions': [str(sol) for sol in solutions],
                'steps': steps,
                'type': 'algebraic'
            }
        else:
            return {
                'success': False,
                'error': 'No solutions found',
                'steps': steps
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Error solving equation: {str(e)}',
            'steps': []
        }

def solve_arithmetic(expression):
    """Solve arithmetic expressions"""
    try:
        # Use SymPy for safe evaluation
        result = sp.sympify(expression)
        evaluated = float(result.evalf())
        
        steps = [
            f"Expression: {expression}",
            f"Result: {evaluated}"
        ]
        
        return {
            'success': True,
            'result': evaluated,
            'steps': steps,
            'type': 'arithmetic'
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Error evaluating expression: {str(e)}',
            'steps': []
        }

def generate_graph(expression, x_min=-10, x_max=10):
    """Generate graph for mathematical expressions"""
    try:
        x = sp.Symbol('x')
        expr = sp.sympify(expression)
        
        # Convert to numpy function
        f = sp.lambdify(x, expr, 'numpy')
        
        # Generate x values
        x_vals = np.linspace(x_min, x_max, 1000)
        y_vals = f(x_vals)
        
        # Create plot
        plt.figure(figsize=(10, 8))
        plt.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'y = {expression}')
        plt.grid(True, alpha=0.3)
        plt.axhline(y=0, color='k', linewidth=0.5)
        plt.axvline(x=0, color='k', linewidth=0.5)
        plt.xlabel('x', fontsize=12)
        plt.ylabel('y', fontsize=12)
        plt.title(f'Graph of y = {expression}', fontsize=14)
        plt.legend()
        
        # Save to base64
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        plt.close()
        
        return {
            'success': True,
            'image': img_base64,
            'expression': expression
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Error generating graph: {str(e)}'
        }

def solve_word_problem(problem_text, language='english'):
    """Solve word problems using OpenAI API"""
    if not openai_client:
        return {
            'success': False,
            'error': 'OpenAI API not configured'
        }
    
    try:
        prompt = f"""
        Solve this math word problem step by step. Provide the solution in {language}.
        
        Problem: {problem_text}
        
        Please respond in JSON format with the following structure:
        {{
            "solution": "final answer",
            "steps": ["step 1", "step 2", "step 3", ...],
            "mathematical_expression": "the mathematical expression used",
            "explanation": "brief explanation of the approach"
        }}
        """
        
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a helpful math tutor that solves word problems step by step."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        return {
            'success': True,
            'solution': result.get('solution', ''),
            'steps': result.get('steps', []),
            'expression': result.get('mathematical_expression', ''),
            'explanation': result.get('explanation', '')
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Error solving word problem: {str(e)}'
        }

def generate_quiz_questions(difficulty='medium', count=5):
    """Generate math quiz questions"""
    questions = []
    
    if difficulty == 'easy':
        for i in range(count):
            a, b = np.random.randint(1, 20, 2)
            op = np.random.choice(['+', '-', '*'])
            if op == '+':
                question = f"{a} + {b}"
                answer = a + b
            elif op == '-':
                question = f"{a} - {b}" if a > b else f"{b} - {a}"
                answer = abs(a - b)
            else:  # multiplication
                question = f"{a} × {b}"
                answer = a * b
            
            questions.append({
                'question': question,
                'answer': answer,
                'type': 'arithmetic'
            })
    
    elif difficulty == 'medium':
        for i in range(count):
            if np.random.random() < 0.5:
                # Quadratic equations
                a, b, c = np.random.randint(-10, 11, 3)
                while a == 0:
                    a = np.random.randint(-10, 11)
                question = f"Solve: {a}x² + {b}x + {c} = 0"
                x = sp.Symbol('x')
                eq = a*x**2 + b*x + c
                solutions = sp.solve(eq, x)
                answer = str(solutions)
            else:
                # Linear equations
                a, b = np.random.randint(1, 20, 2)
                question = f"Solve: {a}x + {b} = 0"
                answer = str(-b/a)
            
            questions.append({
                'question': question,
                'answer': answer,
                'type': 'algebraic'
            })
    
    else:  # hard
        for i in range(count):
            # Complex algebraic expressions
            coeffs = np.random.randint(-5, 6, 4)
            while coeffs[0] == 0:
                coeffs[0] = np.random.randint(-5, 6)
            
            question = f"Solve: {coeffs[0]}x³ + {coeffs[1]}x² + {coeffs[2]}x + {coeffs[3]} = 0"
            x = sp.Symbol('x')
            eq = coeffs[0]*x**3 + coeffs[1]*x**2 + coeffs[2]*x + coeffs[3]
            solutions = sp.solve(eq, x)
            answer = str(solutions)
            
            questions.append({
                'question': question,
                'answer': answer,
                'type': 'algebraic'
            })
    
    return questions

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/solve', methods=['POST'])
def solve_problem():
    """API endpoint to solve math problems"""
    data = request.json
    problem_type = data.get('type', 'arithmetic')
    expression = data.get('expression', '')
    
    if problem_type == 'arithmetic':
        result = solve_arithmetic(expression)
    elif problem_type == 'algebraic':
        result = solve_algebraic_equation(expression)
    elif problem_type == 'word_problem':
        language = data.get('language', 'english')
        result = solve_word_problem(expression, language)
    else:
        result = {
            'success': False,
            'error': 'Unknown problem type'
        }
    
    return jsonify(result)

@app.route('/api/graph', methods=['POST'])
def create_graph():
    """API endpoint to generate graphs"""
    data = request.json
    expression = data.get('expression', 'x')
    x_min = data.get('x_min', -10)
    x_max = data.get('x_max', 10)
    
    result = generate_graph(expression, x_min, x_max)
    return jsonify(result)

@app.route('/api/quiz', methods=['POST'])
def generate_quiz():
    """API endpoint to generate quiz questions"""
    data = request.json
    difficulty = data.get('difficulty', 'medium')
    count = data.get('count', 5)
    
    questions = generate_quiz_questions(difficulty, count)
    return jsonify({
        'success': True,
        'questions': questions
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
