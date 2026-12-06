import os
import logging
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "promptstudy-dev-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, content_type="explanation"):
    """Call Together AI API to generate content based on prompt and type"""
    try:
        # Customize system prompts based on content type
        system_prompts = {
            "explanation": "You are an expert educator. Provide clear, comprehensive explanations with examples. Structure your response with headings, bullet points, and key takeaways.",
            "quiz": "You are a quiz generator. Create 5-7 multiple choice questions with 4 options each (A, B, C, D). Include the correct answer and brief explanations. Format as JSON with 'questions' array containing 'question', 'options', 'correct', 'explanation' fields.",
            "notes": "You are a note-taking assistant. Create organized study notes with clear headings, bullet points, key concepts, and summaries. Use proper formatting with sections and subsections.",
            "flashcards": "You are a flashcard creator. Generate 8-10 flashcards in JSON format with 'cards' array containing 'front' (question/term) and 'back' (answer/definition) fields. Make them concise but informative.",
            "summary": "You are a summarization expert. Provide a concise but comprehensive summary with key points, main concepts, and important details organized clearly."
        }
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {
                    "role": "system",
                    "content": system_prompts.get(content_type, system_prompts["explanation"])
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
            "stream": False
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        
        # For quiz and flashcard types, try to parse as JSON
        if content_type in ["quiz", "flashcards"]:
            try:
                # Clean the content to extract JSON
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start != -1 and json_end != 0:
                    json_content = content[json_start:json_end]
                    parsed_json = json.loads(json_content)
                    return {"success": True, "content": parsed_json, "raw_content": content}
            except json.JSONDecodeError:
                # If JSON parsing fails, return raw content
                pass
        
        return {"success": True, "content": content}
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {str(e)}")
        return {"success": False, "error": f"API request failed: {str(e)}"}
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return {"success": False, "error": f"Unexpected error: {str(e)}"}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_content():
    """Generate AI content based on prompt and type"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        content_type = data.get('type', 'explanation')
        
        if not prompt:
            return jsonify({"success": False, "error": "Prompt is required"}), 400
        
        logging.info(f"Generating {content_type} for prompt: {prompt}")
        
        result = call_together_ai(prompt, content_type)
        
        if result["success"]:
            return jsonify(result)
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logging.error(f"Error in generate_content: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/challenge', methods=['POST'])
def generate_challenge():
    """Generate study challenge prompts for a subject"""
    try:
        data = request.get_json()
        subject = data.get('subject', '').strip()
        
        if not subject:
            return jsonify({"success": False, "error": "Subject is required"}), 400
        
        challenge_prompt = f"Create 5 study prompts for {subject} that would help someone learn the key concepts. Each prompt should be a question or task that encourages active learning. Format as a simple list."
        
        result = call_together_ai(challenge_prompt, "explanation")
        
        if result["success"]:
            # Parse the response to extract individual prompts
            content = result["content"]
            lines = content.split('\n')
            prompts = []
            
            for line in lines:
                line = line.strip()
                if line and (line.startswith('-') or line.startswith('*') or line[0].isdigit()):
                    # Clean up the prompt
                    clean_prompt = line.lstrip('- *0123456789. ').strip()
                    if clean_prompt:
                        prompts.append(clean_prompt)
            
            return jsonify({"success": True, "prompts": prompts[:5]})  # Limit to 5 prompts
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logging.error(f"Error in generate_challenge: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/revision', methods=['POST'])
def generate_revision():
    """Generate revision checklist for a topic"""
    try:
        data = request.get_json()
        topic = data.get('topic', '').strip()
        
        if not topic:
            return jsonify({"success": False, "error": "Topic is required"}), 400
        
        revision_prompt = f"Create a comprehensive revision checklist for {topic}. Include key concepts to review, important formulas or facts to remember, and suggested practice activities. Format as organized sections with bullet points."
        
        result = call_together_ai(revision_prompt, "notes")
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Error in generate_revision: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
