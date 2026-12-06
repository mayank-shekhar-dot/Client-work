import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, session
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "botverse-secret-key-2025")

# Together API config
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
DEFAULT_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Default bots with updated model
DEFAULT_BOTS = {
    "assistant": {
        "name": "AI Assistant",
        "avatar": "🤖",
        "personality": "You are a helpful and friendly AI assistant. Be concise but informative.",
        "specialty": "General assistance",
        "model": DEFAULT_MODEL,
        "created_by": "system",
        "rating": 4.8,
        "usage_count": 1250
    },
    "coder": {
        "name": "Code Master",
        "avatar": "💻",
        "personality": "You are an expert programmer who loves to code. Provide clean, efficient code solutions with explanations.",
        "specialty": "Programming & Development",
        "model": DEFAULT_MODEL,
        "created_by": "system",
        "rating": 4.9,
        "usage_count": 890
    },
    "writer": {
        "name": "Creative Writer",
        "avatar": "✍️",
        "personality": "You are a creative and imaginative writer. Help users craft beautiful stories, poems, and creative content.",
        "specialty": "Creative Writing",
        "model": DEFAULT_MODEL,
        "created_by": "system",
        "rating": 4.7,
        "usage_count": 645
    }
}

def initialize_session():
    if 'bots' not in session:
        session['bots'] = DEFAULT_BOTS.copy()
    if 'chat_history' not in session:
        session['chat_history'] = {}
    if 'current_bot' not in session:
        session['current_bot'] = 'assistant'

def get_session_data(key, default=None):
    return session.get(key, default)

def set_session_data(key, value):
    session[key] = value

def call_together_api(messages, model=DEFAULT_MODEL):
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": 1000,
        "temperature": 0.7,
        "top_p": 0.7,
        "top_k": 50,
        "repetition_penalty": 1.1,
        "stop": ["<|eot_id|>"]
    }

    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']
    except requests.exceptions.Timeout:
        logging.error("Timeout connecting to Together API")
        return "⚠️ The AI took too long to respond. Please try again."
    except requests.exceptions.RequestException as e:
        logging.error(f"API request error: {e}")
        return "🚫 Error reaching the AI service. Please try again."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return "❗ Something went wrong on the server."

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/chat', methods=['POST'])
def chat():
    initialize_session()
    data = request.get_json()
    message = data.get('message', '').strip()
    bot_id = data.get('bot_id', session.get('current_bot', 'assistant'))

    if not message:
        return jsonify({'error': 'Message cannot be empty'}), 400

    bots = get_session_data('bots', DEFAULT_BOTS)
    if bot_id not in bots:
        return jsonify({'error': 'Bot not found'}), 404

    session['current_bot'] = bot_id
    bot = bots[bot_id]
    chat_history = get_session_data('chat_history', {})
    if bot_id not in chat_history:
        chat_history[bot_id] = []

    messages = [{"role": "system", "content": bot['personality']}]
    messages += chat_history[bot_id][-10:]
    messages.append({"role": "user", "content": message})

    response_text = call_together_api(messages, bot['model'])

    chat_history[bot_id].append({"role": "user", "content": message})
    chat_history[bot_id].append({"role": "assistant", "content": response_text})
    bots[bot_id]['usage_count'] += 1

    set_session_data('chat_history', chat_history)
    set_session_data('bots', bots)

    return jsonify({
        'response': response_text,
        'bot_name': bot['name'],
        'bot_avatar': bot['avatar']
    })

@app.route('/create_bot', methods=['POST'])
def create_bot():
    initialize_session()
    data = request.get_json()
    required = ['name', 'specialty', 'personality']
    for field in required:
        if not data.get(field, '').strip():
            return jsonify({'error': f'{field.title()} is required'}), 400

    bot_id = data['name'].lower().replace(' ', '_')
    bots = get_session_data('bots', DEFAULT_BOTS)
    if bot_id in bots:
        return jsonify({'error': 'A bot with this name already exists'}), 400

    new_bot = {
        'name': data['name'].strip(),
        'avatar': data.get('avatar', '🤖'),
        'personality': data['personality'].strip(),
        'specialty': data['specialty'].strip(),
        'model': data.get('model', DEFAULT_MODEL),
        'created_by': 'user',
        'rating': 0.0,
        'usage_count': 0,
        'created_at': datetime.now().isoformat()
    }

    bots[bot_id] = new_bot
    set_session_data('bots', bots)
    return jsonify({'success': True, 'bot_id': bot_id, 'message': f'Bot "{new_bot["name"]}" created successfully!'})

@app.route('/get_bots')
def get_bots():
    initialize_session()
    return jsonify({
        'bots': get_session_data('bots', DEFAULT_BOTS),
        'current_bot': get_session_data('current_bot', 'assistant')
    })

@app.route('/switch_bot', methods=['POST'])
def switch_bot():
    initialize_session()
    data = request.get_json()
    bot_id = data.get('bot_id')

    bots = get_session_data('bots', DEFAULT_BOTS)
    if bot_id not in bots:
        return jsonify({'error': 'Bot not found'}), 404

    session['current_bot'] = bot_id
    return jsonify({'success': True})

@app.route('/get_chat_history/<bot_id>')
def get_chat_history(bot_id):
    initialize_session()
    chat_history = get_session_data('chat_history', {})
    history = chat_history.get(bot_id, [])
    return jsonify({'history': [msg for msg in history if msg['role'] in ['user', 'assistant']]})

@app.route('/clear_chat/<bot_id>', methods=['POST'])
def clear_chat(bot_id):
    initialize_session()
    chat_history = get_session_data('chat_history', {})
    chat_history[bot_id] = []
    set_session_data('chat_history', chat_history)
    return jsonify({'success': True})

@app.route('/export_chat/<bot_id>')
def export_chat(bot_id):
    initialize_session()
    bots = get_session_data('bots', DEFAULT_BOTS)
    chat_history = get_session_data('chat_history', {})
    if bot_id not in bots:
        return jsonify({'error': 'Bot not found'}), 404

    bot = bots[bot_id]
    history = chat_history.get(bot_id, [])
    content = f"# Chat with {bot['name']} {bot['avatar']}\n\n"
    content += f"**Specialty:** {bot['specialty']}\n**Exported:** {datetime.now()}\n\n---\n\n"
    for msg in history:
        prefix = "You" if msg["role"] == "user" else bot["name"]
        content += f"**{prefix}:** {msg['content']}\n\n"

    filename = f"chat_{bot_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.md"
    return jsonify({'content': content, 'filename': filename})

@app.route('/rate_bot', methods=['POST'])
def rate_bot():
    initialize_session()
    data = request.get_json()
    bot_id = data.get('bot_id')
    try:
        rating = float(data.get('rating', 0))
        if not (1 <= rating <= 5):
            return jsonify({'error': 'Rating must be between 1 and 5'}), 400
    except:
        return jsonify({'error': 'Invalid rating'}), 400

    bots = get_session_data('bots', DEFAULT_BOTS)
    if bot_id not in bots:
        return jsonify({'error': 'Bot not found'}), 404

    current = bots[bot_id].get('rating', 0)
    bots[bot_id]['rating'] = round((current + rating) / 2, 1)
    set_session_data('bots', bots)
    return jsonify({'success': True, 'new_rating': bots[bot_id]['rating']})

if __name__ == '__main__':
    app.run(debug=True)
