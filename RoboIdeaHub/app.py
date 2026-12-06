import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from flask_cors import CORS
import requests
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, max_tokens=500, temperature=0.7):
    """Make a call to Together AI API"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }

        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        if "choices" in result and result["choices"]:
            return result["choices"][0]["message"]["content"].strip()
        else:
            logging.error(f"Invalid response format: {result}")
            return "Error: Invalid response from AI service."

    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return "Error: Unable to connect to AI service. Please check your API key and try again."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"Error: {str(e)}"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate-idea', methods=['POST'])
def generate_idea():
    try:
        data = request.get_json()
        category = data.get('category', 'general')
        custom_prompt = data.get('custom_prompt', '')

        templates = {
            'startup': "Generate a creative and innovative startup idea. Include a brief description of the problem it solves, target market, and unique value proposition. Make it practical and implementable.",
            'app': "Generate a mobile or web app concept. Describe the core functionality, target users, key features, and why it would be useful or entertaining.",
            'blog': "Generate engaging blog post topics that would attract readers. Include the angle, target audience, and why this topic is timely or relevant.",
            'innovation': "Generate an innovative solution to a common problem. Focus on emerging technologies, user needs, or market gaps. Be creative but realistic.",
            'general': "Generate a creative and practical idea that could solve a real problem or fulfill a need. Be specific about the implementation and target audience."
        }

        prompt = custom_prompt if custom_prompt else templates.get(category, templates['general'])
        prompt += "\n\nFormat your response with a clear title, brief description, and key points. Keep it concise but comprehensive."

        result = call_together_ai(prompt, max_tokens=400, temperature=0.8)

        return jsonify({
            'success': True,
            'idea': result,
            'category': category
        })

    except Exception as e:
        logging.error(f"Error generating idea: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/refine-idea', methods=['POST'])
def refine_idea():
    try:
        data = request.get_json()
        idea = data.get('idea', '')
        mode = data.get('mode', 'expand')

        if not idea:
            return jsonify({'success': False, 'error': 'No idea provided'}), 400

        refinement_prompts = {
            'expand': f"Expand on this idea with more details, potential features, and implementation strategies:\n\n{idea}",
            'summarize': f"Summarize this idea into a concise, clear elevator pitch:\n\n{idea}",
            'improve': f"Improve this idea by identifying weaknesses and suggesting enhancements:\n\n{idea}",
            'use_cases': f"Generate 5 specific use cases or applications for this idea:\n\n{idea}",
            'monetization': f"Suggest monetization strategies and revenue models for this idea:\n\n{idea}"
        }

        prompt = refinement_prompts.get(mode, refinement_prompts['expand'])
        result = call_together_ai(prompt, max_tokens=500, temperature=0.6)

        return jsonify({
            'success': True,
            'refined_idea': result,
            'mode': mode
        })

    except Exception as e:
        logging.error(f"Error refining idea: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-tags', methods=['POST'])
def generate_tags():
    try:
        data = request.get_json()
        idea = data.get('idea', '')

        if not idea:
            return jsonify({'success': False, 'error': 'No idea provided'}), 400

        prompt = f"""Analyze this idea and generate 3-5 relevant tags/categories. Focus on industry, technology, target market, and problem domain. Return only the tags separated by commas, no additional text:\n\n{idea}\n\nTags:"""

        result = call_together_ai(prompt, max_tokens=100, temperature=0.3)
        tags = [tag.strip().replace('#', '') for tag in result.split(',') if tag.strip()]
        tags = tags[:5]

        return jsonify({'success': True, 'tags': tags})

    except Exception as e:
        logging.error(f"Error generating tags: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-pitch', methods=['POST'])
def generate_pitch():
    try:
        data = request.get_json()
        idea = data.get('idea', '')

        if not idea:
            return jsonify({'success': False, 'error': 'No idea provided'}), 400

        prompt = f"""Create a compelling 60-second elevator pitch for this idea. Include:\n1. Hook/Problem statement\n2. Solution overview\n3. Target market\n4. Unique value proposition\n5. Call to action\n\nIdea: {idea}\n\nPitch:"""

        result = call_together_ai(prompt, max_tokens=400, temperature=0.7)

        return jsonify({'success': True, 'pitch': result})

    except Exception as e:
        logging.error(f"Error generating pitch: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/daily-inspiration', methods=['GET'])
def daily_inspiration():
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        prompt = f"""Generate daily inspiration for entrepreneurs and innovators for {today}. Include:\n1. An inspiring quote related to innovation or entrepreneurship\n2. A trending problem that needs solving\n3. A motivational thought for the day\n\nFormat it nicely and keep it concise."""

        result = call_together_ai(prompt, max_tokens=300, temperature=0.8)

        return jsonify({'success': True, 'inspiration': result, 'date': today})

    except Exception as e:
        logging.error(f"Error generating daily inspiration: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
