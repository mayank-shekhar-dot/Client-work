import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Model configurations
CODE_GENERATION_MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
CODE_EXPLANATION_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def call_together_api(prompt, model):
    """Make API call to Together AI"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2000,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        raise Exception(f"API request failed: {str(e)}")
    except KeyError as e:
        logging.error(f"Unexpected API response format: {e}")
        raise Exception("Unexpected API response format")

def generate_code_prompt(task_description):
    """Generate prompt for code generation tasks"""
    return f"""You are an expert programmer. Generate complete, working code for the following task:

Task: {task_description}

Please provide your response in the following JSON format:
{{
    "title": "Brief descriptive title for the code",
    "code": "Complete working code here",
    "explanation": "Brief explanation of what the code does and how it works"
}}

Make sure the code is complete, functional, and follows best practices."""

def fix_bug_prompt(broken_code):
    """Generate prompt for bug fixing tasks"""
    return f"""You are an expert debugger. Fix the bugs in the following code:

Broken Code:
{broken_code}

Please provide your response in the following JSON format:
{{
    "title": "Bug Fix Summary",
    "code": "Fixed code here",
    "explanation": "Explanation of what bugs were found and how they were fixed"
}}

Ensure the fixed code is complete and functional."""

def explain_code_prompt(code):
    """Generate prompt for code explanation tasks"""
    return f"""You are an expert code reviewer. Explain what the following code does:

Code:
{code}

Please provide your response in the following JSON format:
{{
    "title": "Code Explanation",
    "code": "{code}",
    "explanation": "Detailed explanation of what this code does, how it works, and any important concepts"
}}

Provide a clear, detailed explanation that would help someone understand the code."""

def rewrite_code_prompt(code):
    """Generate prompt for code rewriting tasks"""
    return f"""You are an expert code refactorer. Improve the style, structure, and readability of the following code:

Original Code:
{code}

Please provide your response in the following JSON format:
{{
    "title": "Code Improvement",
    "code": "Improved code here",
    "explanation": "Explanation of what improvements were made and why"
}}

Focus on better naming, structure, efficiency, and readability while maintaining functionality."""

def convert_language_prompt(code, target_language):
    """Generate prompt for language conversion tasks"""
    return f"""You are an expert programmer. Convert the following code to {target_language}:

Original Code:
{code}

Target Language: {target_language}

Please provide your response in the following JSON format:
{{
    "title": "Code Conversion to {target_language}",
    "code": "Converted code here",
    "explanation": "Explanation of the conversion process and any important differences"
}}

Ensure the converted code is idiomatic and follows best practices for {target_language}."""

def generate_docstring_prompt(code):
    """Generate prompt for docstring generation tasks"""
    return f"""You are an expert documentation writer. Add comprehensive docstrings and comments to the following code:

Code:
{code}

Please provide your response in the following JSON format:
{{
    "title": "Documented Code",
    "code": "Code with docstrings and comments added",
    "explanation": "Explanation of the documentation added and coding standards followed"
}}

Add proper docstrings, inline comments, and follow documentation best practices."""

def generate_tests_prompt(code):
    """Generate prompt for unit test generation tasks"""
    return f"""You are an expert test writer. Generate comprehensive unit tests for the following code:

Code:
{code}

Please provide your response in the following JSON format:
{{
    "title": "Unit Tests",
    "code": "Complete unit test code here",
    "explanation": "Explanation of the test cases and what they cover"
}}

Generate thorough unit tests that cover different scenarios, edge cases, and error conditions."""

def explain_error_prompt(error_message):
    """Generate prompt for error explanation tasks"""
    return f"""You are an expert debugging assistant. Explain the following error message and provide solutions:

Error Message:
{error_message}

Please provide your response in the following JSON format:
{{
    "title": "Error Explanation",
    "code": "Example code showing how to fix this error (if applicable)",
    "explanation": "Detailed explanation of what this error means, why it occurs, and how to fix it"
}}

Provide clear explanations and actionable solutions."""

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')


@app.route('/api/process', methods=['POST'])
def process_request():
    """Handle all AI processing requests"""
    try:
        data = request.get_json()
        task_type = data.get('task_type')
        input_text = data.get('input_text', '')
        target_language = data.get('target_language', '')
        
        # Determine which model to use and generate appropriate prompt
        if task_type == 'generate':
            model = CODE_GENERATION_MODEL
            prompt = generate_code_prompt(input_text)
        elif task_type == 'fix':
            model = CODE_GENERATION_MODEL
            prompt = fix_bug_prompt(input_text)
        elif task_type == 'explain':
            model = CODE_EXPLANATION_MODEL
            prompt = explain_code_prompt(input_text)
        elif task_type == 'rewrite':
            model = CODE_GENERATION_MODEL
            prompt = rewrite_code_prompt(input_text)
        elif task_type == 'convert':
            model = CODE_GENERATION_MODEL
            prompt = convert_language_prompt(input_text, target_language)
        elif task_type == 'docstring':
            model = CODE_GENERATION_MODEL
            prompt = generate_docstring_prompt(input_text)
        elif task_type == 'test':
            model = CODE_GENERATION_MODEL
            prompt = generate_tests_prompt(input_text)
        elif task_type == 'error':
            model = CODE_EXPLANATION_MODEL
            prompt = explain_error_prompt(input_text)
        else:
            return jsonify({'error': 'Invalid task type'}), 400
        
        # Call Together AI API
        api_response = call_together_api(prompt, model)
        
        # Try to parse JSON response
        try:
            # Clean the response to extract JSON
            response_text = api_response.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            result = json.loads(response_text)
            
            # Ensure all required fields are present
            if 'title' not in result:
                result['title'] = 'AI Response'
            if 'code' not in result:
                result['code'] = ''
            if 'explanation' not in result:
                result['explanation'] = api_response
            
            return jsonify(result)
            
        except json.JSONDecodeError:
            # If JSON parsing fails, return a structured response
            return jsonify({
                'title': 'AI Response',
                'code': '',
                'explanation': api_response
            })
    
    except Exception as e:
        logging.error(f"Error processing request: {e}")
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
