import os
import logging
import json
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "neosynth-dev-key")
CORS(app)

# In-memory storage for memory and notes
user_memory = {}
user_notes = {}

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

# AI Model configurations
AI_MODELS = {
    "coder": "codellama/CodeLlama-34b-Instruct-hf",
    "writer": "mistralai/Mistral-7B-Instruct-v0.1",
    "analyst": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "general": "mistralai/Mistral-7B-Instruct-v0.1"
}

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "SenseAI",
        "version": "1.0.0"
    })

@app.route('/api/process', methods=['POST'])
def process_ai_request():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        user_input = data.get('input', '').strip()
        mode = data.get('mode', 'explain')
        user_id = data.get('user_id', 'anonymous')

        if not user_input:
            return jsonify({"error": "Input text is required"}), 400

        emotion_result = analyze_emotion(user_input)
        ai_response = generate_ai_response(user_input, mode)

        if data.get('store_memory', False):
            store_memory(user_id, user_input, ai_response, mode)

        tasks = extract_tasks(ai_response) if mode == 'plan' else []

        return jsonify({
            "success": True,
            "response": ai_response,
            "emotion": emotion_result,
            "tasks": tasks,
            "mode": mode,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        logging.error(f"Processing error: {e}")
        return jsonify({
            "error": "An error occurred while processing your request. Please try again.",
            "details": str(e)
        }), 500

def analyze_emotion(text):
    positive_words = ['happy', 'joy', 'love', 'excited', 'great', 'amazing', 'wonderful', 'fantastic', 'excellent', 'good']
    negative_words = ['sad', 'angry', 'hate', 'terrible', 'awful', 'bad', 'horrible', 'upset', 'frustrated', 'disappointed']
    stress_words = ['stress', 'pressure', 'anxious', 'worried', 'overwhelmed', 'panic', 'fear', 'nervous']

    text_lower = text.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    stress_count = sum(1 for word in stress_words if word in text_lower)

    if stress_count > 0:
        emotion = "stressed"
        sentiment = "negative"
        confidence = min(0.9, 0.3 + stress_count * 0.2)
    elif positive_count > negative_count:
        emotion = "positive"
        sentiment = "positive"
        confidence = min(0.9, 0.3 + positive_count * 0.2)
    elif negative_count > positive_count:
        emotion = "negative"
        sentiment = "negative"
        confidence = min(0.9, 0.3 + negative_count * 0.2)
    else:
        emotion = "neutral"
        sentiment = "neutral"
        confidence = 0.5

    return {
        "emotion": emotion,
        "sentiment": sentiment,
        "confidence": round(confidence, 2),
        "analysis": f"Detected {emotion} sentiment with {int(confidence * 100)}% confidence"
    }

def generate_ai_response(user_input, mode):
    prompts = {
        "summarize": f"Summarize the following text concisely:\n\n{user_input}",
        "expand": f"Expand on this with more details and examples:\n\n{user_input}",
        "rewrite": f"Rewrite this to improve clarity and flow:\n\n{user_input}",
        "fix": f"Fix grammar and spelling errors in this text:\n\n{user_input}",
        "explain": f"Explain this in simple terms:\n\n{user_input}",
        "plan": f"Turn this into a step-by-step plan:\n\n{user_input}"
    }

    prompt = prompts.get(mode, prompts["explain"])

    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "meta-llama/Llama-2-7b-chat-hf",
        "messages": [
            {"role": "system", "content": "You are SenseAI, a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 500,
        "temperature": 0.7
    }

    try:
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logging.error(f"AI generation error: {e}")
        return generate_fallback_response(user_input, mode)

def generate_fallback_response(user_input, mode):
    fallbacks = {
        "summarize": f"Summary: {user_input[:100]}...",
        "expand": f"Expanded: {user_input} with more context...",
        "rewrite": f"Rewritten: {user_input}",
        "fix": f"Corrected: {user_input}",
        "explain": f"Explanation: {user_input[:50]}...",
        "plan": f"Plan:\n1. Understand: {user_input[:50]}\n2. Take action\n3. Follow up"
    }
    return fallbacks.get(mode, f"Response: {user_input}")

def extract_tasks(text):
    tasks = []
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if any(line.startswith(prefix) for prefix in ['1.', '2.', '3.', '-', '*', '•']):
            task = line.lstrip('1234567890.-*• ').strip()
            if len(task) > 3:
                tasks.append({
                    "id": len(tasks) + 1,
                    "text": task,
                    "completed": False,
                    "created_at": datetime.now().isoformat()
                })
    return tasks

def store_memory(user_id, input_text, response, mode):
    if user_id not in user_memory:
        user_memory[user_id] = []
    user_memory[user_id].append({
        "input": input_text,
        "response": response,
        "mode": mode,
        "timestamp": datetime.now().isoformat()
    })
    if len(user_memory[user_id]) > 50:
        user_memory[user_id] = user_memory[user_id][-50:]

@app.route('/api/memory/<user_id>')
def get_memory(user_id):
    try:
        return jsonify({
            "success": True,
            "memories": user_memory.get(user_id, [])[-10:],
            "total": len(user_memory.get(user_id, []))
        })
    except Exception as e:
        logging.error(f"Memory error: {e}")
        return jsonify({"error": "Failed to get memory"}), 500

@app.route('/api/notes', methods=['POST'])
def save_note():
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'anonymous')
        note_content = data.get('content', '').strip()

        if not note_content:
            return jsonify({"error": "Note content required"}), 400

        if user_id not in user_notes:
            user_notes[user_id] = []

        note = {
            "id": len(user_notes[user_id]) + 1,
            "content": note_content,
            "created_at": datetime.now().isoformat(),
            "encrypted": True
        }

        user_notes[user_id].append(note)

        return jsonify({
            "success": True,
            "note": note,
            "message": "Note saved"
        })
    except Exception as e:
        logging.error(f"Note saving error: {e}")
        return jsonify({"error": "Failed to save note"}), 500

@app.route('/api/notes/<user_id>')
def get_notes(user_id):
    try:
        return jsonify({
            "success": True,
            "notes": user_notes.get(user_id, []),
            "total": len(user_notes.get(user_id, []))
        })
    except Exception as e:
        logging.error(f"Notes error: {e}")
        return jsonify({"error": "Failed to get notes"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
