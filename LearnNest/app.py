import os
import logging
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "learnnest-dev-key")
CORS(app)

# Together AI Configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/inference"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

class AITutor:
    def __init__(self):
        self.api_key = TOGETHER_API_KEY
        self.model = MODEL_NAME

    def generate_response(self, prompt, system_message="You are a helpful AI tutor."):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "prompt": f"[INST] {system_message}\n\n{prompt} [/INST]",
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "repetition_penalty": 1.1
        }

        try:
            response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Safely handle all valid Together AI output formats
            if isinstance(data, dict):
                if "output" in data:
                    output = data["output"]
                    if isinstance(output, dict) and "choices" in output:
                        return output["choices"][0].get("text", "").strip()
                    elif isinstance(output, str):
                        return output.strip()
                elif "choices" in data:
                    return data["choices"][0].get("text", "").strip()

            logger.warning("Unknown AI output format: %s", json.dumps(data, indent=2))
            return "⚠️ Sorry, the AI couldn't understand the request format. Try rephrasing."

        except Exception as e:
            logger.error(f"AI API Error: {str(e)}")
            return "⚠️ AI is currently unreachable. Please try again later."

# Initialize AI instance
ai_tutor = AITutor()

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400

        system_prompt = """You are LearnNest AI Tutor, a friendly and knowledgeable educational assistant.
        Help students learn by:
        - Explaining concepts clearly
        - Breaking down difficult topics
        - Providing examples and analogies
        - Being patient and supportive"""

        ai_response = ai_tutor.generate_response(user_message, system_prompt)
        return jsonify({'response': ai_response, 'status': 'success'})
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return jsonify({'error': 'Failed to process chat'}), 500

@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    try:
        data = request.get_json()
        content = data.get('content', '')
        num_questions = data.get('num_questions', 5)
        if not content:
            return jsonify({'error': 'No content provided'}), 400

        quiz_prompt = f"""Based on the following content, create {num_questions} multiple-choice quiz questions.

        Content: {content}

        Format your response as a JSON array where each question has:
        - "question"
        - "options": list of 4 choices (A–D)
        - "correct": correct answer letter
        - "explanation": why it's correct."""

        ai_response = ai_tutor.generate_response(quiz_prompt, "You are a quiz generator.")
        return jsonify({'quiz': ai_response, 'status': 'success'})
    except Exception as e:
        logger.error(f"Quiz error: {str(e)}")
        return jsonify({'error': 'Failed to generate quiz'}), 500

@app.route('/api/summarize', methods=['POST'])
def summarize():
    try:
        data = request.get_json()
        content = data.get('content', '')
        if not content:
            return jsonify({'error': 'No content provided'}), 400

        summary_prompt = f"""Please summarize this content with:
        - Main theme
        - Key points (bullets)
        - Definitions
        - Takeaways
        
        Content: {content}"""

        ai_response = ai_tutor.generate_response(summary_prompt, "You are an educational summarizer.")
        return jsonify({'summary': ai_response, 'status': 'success'})
    except Exception as e:
        logger.error(f"Summary error: {str(e)}")
        return jsonify({'error': 'Failed to summarize content'}), 500

@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    try:
        data = request.get_json()
        content = data.get('content', '')
        num_cards = data.get('num_cards', 10)
        if not content:
            return jsonify({'error': 'No content provided'}), 400

        flashcard_prompt = f"""Create {num_cards} educational flashcards from this content:
        
        Content: {content}
        
        Format as JSON array:
        - "front": question or term
        - "back": answer or definition
        - "category": subject"""

        ai_response = ai_tutor.generate_response(flashcard_prompt, "You are a flashcard creator.")
        return jsonify({'flashcards': ai_response, 'status': 'success'})
    except Exception as e:
        logger.error(f"Flashcard error: {str(e)}")
        return jsonify({'error': 'Failed to generate flashcards'}), 500

@app.route('/api/explain-image', methods=['POST'])
def explain_image():
    try:
        data = request.get_json()
        question = data.get('question', 'Explain this image.')
        explain_prompt = f"""A student uploaded an image with this question: {question}.
        
        Since image input is not visible, give tips on:
        1. Understanding diagrams
        2. Extracting info from visuals
        3. Studying effectively with images"""

        ai_response = ai_tutor.generate_response(explain_prompt, "You are a visual learning assistant.")
        return jsonify({'explanation': ai_response, 'status': 'success'})
    except Exception as e:
        logger.error(f"Image explanation error: {str(e)}")
        return jsonify({'error': 'Failed to process image explanation'}), 500

@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'service': 'LearnNest AI'})

if __name__ == '__main__':
    logger.info("✅ LearnNest AI Backend running...")
    app.run(host='0.0.0.0', port=5000, debug=True)
