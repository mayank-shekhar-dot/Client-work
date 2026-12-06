import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Available Together AI models
AVAILABLE_MODELS = [
    "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "codellama/CodeLlama-34b-Instruct-hf",
    "meta-llama/Llama-2-70b-chat-hf",
    "NousResearch/Nous-Hermes-2-Mixtral-8x7B-DPO",
    "teknium/OpenHermes-2.5-Mistral-7B",
    "mistralai/Mistral-7B-Instruct-v0.1"
]

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available Together AI models"""
    return jsonify(AVAILABLE_MODELS)

@app.route('/api/generate', methods=['POST'])
def generate():
    """Generate AI response using Together AI"""
    try:
        data = request.json
        user_input = data.get('user_input', '')
        model = data.get('model', 'mistralai/Mixtral-8x7B-Instruct-v0.1')
        prompt_template = data.get('prompt_template', '')
        bot_name = data.get('bot_name', 'AI Assistant')
        
        # Create the full prompt
        system_prompt = f"You are {bot_name}. {prompt_template}"
        
        # Prepare the request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': model,
            'messages': [
                {
                    'role': 'system',
                    'content': system_prompt
                },
                {
                    'role': 'user',
                    'content': user_input
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.7,
            'top_p': 0.9,
            'stop': None
        }
        
        logging.debug(f"Sending request to Together AI: {payload}")
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            return jsonify({
                'success': True,
                'response': ai_response
            })
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'success': False,
                'error': f'API Error: {response.status_code}'
            }), 500
            
    except Exception as e:
        logging.error(f"Error generating response: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/export', methods=['POST'])
def export_bot():
    """Export bot configuration as downloadable files"""
    try:
        data = request.json
        bot_name = data.get('bot_name', 'MyBot')
        model = data.get('model', 'mistralai/Mixtral-8x7B-Instruct-v0.1')
        prompt_template = data.get('prompt_template', '')
        initial_greeting = data.get('initial_greeting', 'Hello! How can I help you?')
        
        # Generate bot.py file content
        bot_py_content = f'''import os
import requests
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "bot-secret-key")
CORS(app)

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "your-together-api-key")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

BOT_CONFIG = {{
    "name": "{bot_name}",
    "model": "{model}",
    "prompt_template": """{prompt_template}""",
    "initial_greeting": "{initial_greeting}"
}}

@app.route('/')
def index():
    with open('bot.html', 'r') as f:
        return f.read()

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_input = data.get('message', '')
        
        headers = {{
            'Authorization': f'Bearer {{TOGETHER_API_KEY}}',
            'Content-Type': 'application/json'
        }}
        
        system_prompt = f"You are {{BOT_CONFIG['name']}}. {{BOT_CONFIG['prompt_template']}}"
        
        payload = {{
            'model': BOT_CONFIG['model'],
            'messages': [
                {{'role': 'system', 'content': system_prompt}},
                {{'role': 'user', 'content': user_input}}
            ],
            'max_tokens': 1000,
            'temperature': 0.7,
            'top_p': 0.9
        }}
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            return jsonify({{'success': True, 'response': ai_response}})
        else:
            return jsonify({{'success': False, 'error': 'API Error'}}), 500
            
    except Exception as e:
        return jsonify({{'success': False, 'error': str(e)}}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
'''
        
        # Generate bot.html file content
        bot_html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{bot_name}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        body {{ background: #f8f9fa; }}
        .chat-container {{ max-width: 800px; margin: 50px auto; }}
        .chat-box {{ height: 400px; overflow-y: auto; border: 1px solid #dee2e6; border-radius: 10px; padding: 20px; background: white; }}
        .message {{ margin-bottom: 15px; }}
        .user-message {{ text-align: right; }}
        .bot-message {{ text-align: left; }}
        .message-bubble {{ display: inline-block; padding: 10px 15px; border-radius: 20px; max-width: 70%; }}
        .user-bubble {{ background: #007bff; color: white; }}
        .bot-bubble {{ background: #e9ecef; color: #333; }}
        .input-group {{ margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="chat-container">
            <div class="text-center mb-4">
                <h1><i class="fas fa-robot"></i> {bot_name}</h1>
                <p class="text-muted">Powered by Together AI</p>
            </div>
            
            <div id="chatBox" class="chat-box">
                <div class="message bot-message">
                    <div class="message-bubble bot-bubble">
                        {initial_greeting}
                    </div>
                </div>
            </div>
            
            <div class="input-group">
                <input type="text" id="messageInput" class="form-control" placeholder="Type your message...">
                <button id="sendButton" class="btn btn-primary" type="button">
                    <i class="fas fa-paper-plane"></i> Send
                </button>
            </div>
        </div>
    </div>

    <script>
        const chatBox = document.getElementById('chatBox');
        const messageInput = document.getElementById('messageInput');
        const sendButton = document.getElementById('sendButton');

        function addMessage(content, isUser) {{
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${{isUser ? 'user-message' : 'bot-message'}}`;
            
            const bubbleDiv = document.createElement('div');
            bubbleDiv.className = `message-bubble ${{isUser ? 'user-bubble' : 'bot-bubble'}}`;
            bubbleDiv.textContent = content;
            
            messageDiv.appendChild(bubbleDiv);
            chatBox.appendChild(messageDiv);
            chatBox.scrollTop = chatBox.scrollHeight;
        }}

        async function sendMessage() {{
            const message = messageInput.value.trim();
            if (!message) return;

            addMessage(message, true);
            messageInput.value = '';
            sendButton.disabled = true;

            try {{
                const response = await fetch('/api/chat', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ message }})
                }});

                const data = await response.json();
                if (data.success) {{
                    addMessage(data.response, false);
                }} else {{
                    addMessage('Sorry, there was an error processing your request.', false);
                }}
            }} catch (error) {{
                addMessage('Sorry, there was an error connecting to the server.', false);
            }}

            sendButton.disabled = false;
        }}

        sendButton.addEventListener('click', sendMessage);
        messageInput.addEventListener('keypress', (e) => {{
            if (e.key === 'Enter') sendMessage();
        }});
    </script>
</body>
</html>'''
        
        return jsonify({
            'success': True,
            'files': {
                'bot.py': bot_py_content,
                'bot.html': bot_html_content
            }
        })
        
    except Exception as e:
        logging.error(f"Error exporting bot: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
