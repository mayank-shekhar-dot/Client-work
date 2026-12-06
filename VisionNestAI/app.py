import os
import logging
import json
from flask import Flask, request, jsonify, send_from_directory, session
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "vision-nest-ai-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

class VisionNestAI:
    def __init__(self):
        self.model = "mistralai/Mixtral-8x7B-Instruct-v0.1"
        self.api_key = TOGETHER_API_KEY

    def generate_completion(self, prompt, role="general", max_tokens=2000):
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            role_prompts = {
                "business_strategist": "You are a seasoned business strategist with expertise in market analysis, competitive positioning, and strategic planning.",
                "innovation_mentor": "You are an innovation mentor with deep experience in creative problem-solving, emerging technologies, and breakthrough thinking.",
                "product_engineer": "You are a product engineer with expertise in system architecture and product development.",
                "creative_director": "You are a creative director with expertise in design thinking, user experience, and creative storytelling.",
                "general": "You are VisionNestAI, an AI that helps users turn ideas into comprehensive strategic documents."
            }

            system_prompt = role_prompts.get(role, role_prompts["general"])

            data = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": max_tokens,
                "temperature": 0.7,
                "top_p": 0.9
            }

            response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]

        except Exception as e:
            logging.error(f"API Error: {str(e)}")
            return f"Error generating response: {str(e)}"

# ✅ FIX: Create AI instance
ai = VisionNestAI()

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate_vision', methods=['POST'])
def generate_vision():
    try:
        data = request.json
        user_input = data.get('input', '')
        role = data.get('role', 'general')

        prompt = f"""
        Transform this goal/idea into a comprehensive vision document:

        Input: {user_input}

        Please provide a detailed vision document that includes:

        1. Vision Statement
        2. Core Objectives
        3. Potential Benefits
        4. Challenges and Resolutions
        5. Use Cases
        6. Success Metrics
        """

        response = ai.generate_completion(prompt, role)
        return jsonify({'success': True, 'response': response})

    except Exception as e:
        logging.error(f"Vision generation error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/expand_idea', methods=['POST'])
def expand_idea():
    try:
        data = request.json
        user_input = data.get('input', '')
        role = data.get('role', 'general')

        prompt = f"""
        Expand this idea into a detailed breakdown:

        Input: {user_input}

        Include:
        - Problem Analysis
        - Vision
        - Key Components
        - Timeline
        - Impact
        - Resources Needed
        - Success Indicators
        """

        response = ai.generate_completion(prompt, role)
        return jsonify({'success': True, 'response': response})

    except Exception as e:
        logging.error(f"Idea expansion error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/startup_vision', methods=['POST'])
def startup_vision():
    try:
        data = request.json
        user_input = data.get('input', '')
        role = data.get('role', 'business_strategist')

        prompt = f"""
        Create a startup vision plan for:

        Input: {user_input}

        Include:
        1. Elevator Pitch
        2. Business Model
        3. MVP Plan
        4. Target Users
        5. Launch Roadmap
        6. Market Opportunity
        7. Competitive Advantage
        8. Funding Requirements
        9. Milestones
        10. Risk Assessment
        """

        response = ai.generate_completion(prompt, role)
        return jsonify({'success': True, 'response': response})

    except Exception as e:
        logging.error(f"Startup vision error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/enhance_prompt', methods=['POST'])
def enhance_prompt():
    try:
        data = request.json
        user_input = data.get('input', '')

        prompt = f"""
        Enhance this prompt to be more clear, effective, and structured:

        Original: {user_input}

        Provide:
        - Improved Prompt
        - What was changed and why
        """

        response = ai.generate_completion(prompt)
        return jsonify({'success': True, 'response': response})

    except Exception as e:
        logging.error(f"Prompt enhancement error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
