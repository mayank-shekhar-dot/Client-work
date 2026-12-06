import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def format_logic_prompt(question, mode="ask_anything"):
    """Format the prompt based on the selected mode"""
    
    if mode == "ask_anything":
        return f"""Break down the following question with clear logical reasoning:

Question: {question}

Return your answer in this structured format:

**Premise:**
[State the foundational assumptions or facts]

**Supporting Points:**
[List key evidence or reasoning that supports the premise]

**Counterpoints:**
[Present alternative perspectives or potential objections]

**Inference:**
[Explain the logical connections between premises and evidence]

**Conclusion:**
[Present the final reasoned judgment]

Please provide a thorough, logical analysis that demonstrates clear reasoning patterns."""

    elif mode == "argument_evaluator":
        return f"""Evaluate the following argument for logical validity:

Argument: {question}

Analyze this argument using formal logical reasoning:

**Premise Analysis:**
[Identify and evaluate the underlying assumptions]

**Logical Structure:**
[Examine the reasoning chain and connections]

**Potential Fallacies:**
[Identify any logical fallacies or weak reasoning]

**Counterarguments:**
[Present opposing viewpoints or evidence]

**Validity Assessment:**
[Determine if the conclusion follows from the premises]

**Conclusion:**
[Overall evaluation of the argument's logical strength]"""

    elif mode == "debate_mode":
        return f"""Present both sides of the following topic with balanced logical reasoning:

Topic: {question}

Structure your response as a formal debate:

**Position A (Pro):**
- Premise: [State the supporting foundation]
- Key Arguments: [List main supporting points]
- Evidence: [Provide supporting evidence]

**Position B (Con):**
- Premise: [State the opposing foundation]
- Key Arguments: [List main opposing points]
- Evidence: [Provide opposing evidence]

**Logical Analysis:**
[Compare the strength of both positions]

**Synthesis:**
[Present a balanced conclusion considering both sides]"""

    return question

def call_together_ai(prompt):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {
                    "role": "system",
                    "content": "You are LogicEcho, an AI assistant specialized in logical reasoning and structured thinking. Always provide clear, well-reasoned responses with explicit logical structure. Use markdown formatting for better readability."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return f"Error: API request failed with status {response.status_code}"
            
    except requests.exceptions.Timeout:
        logging.error("Together AI API timeout")
        return "Error: Request timed out. Please try again."
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API request error: {str(e)}")
        return f"Error: Failed to connect to AI service. {str(e)}"
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return f"Error: An unexpected error occurred. {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """Handle logic analysis requests"""
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        mode = data.get('mode', 'ask_anything')
        
        if not question:
            return jsonify({'error': 'Please provide a question or statement to analyze.'}), 400
        
        # Format the prompt based on the mode
        formatted_prompt = format_logic_prompt(question, mode)
        
        # Call Together AI
        response = call_together_ai(formatted_prompt)
        
        return jsonify({
            'response': response,
            'question': question,
            'mode': mode
        })
        
    except Exception as e:
        logging.error(f"Error in analyze endpoint: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'LogicEcho'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
