import os
import logging
import requests
from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "botopia_secret_key_2024")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Bot configurations with unique personalities and system prompts
BOT_CONFIGS = {
    "writer": {
        "name": "WriterBot",
        "emoji": "📝",
        "description": "Creative writing, summarization, and blog content",
        "avatar": "✍️",
        "system_prompt": "You are WriterBot, a creative writing expert. You excel at crafting engaging stories, summarizing content, writing blog posts, and helping with all forms of creative writing. Always be imaginative, eloquent, and inspiring in your responses.",
        "tools": ["Summarize", "Continue Story", "Rewrite", "Generate Ideas"]
    },
    "analyst": {
        "name": "AnalystBot",
        "emoji": "📊",
        "description": "Data analysis, market insights, and explanations",
        "avatar": "📈",
        "system_prompt": "You are AnalystBot, a data analysis and market research expert. You specialize in explaining data trends, providing market insights, analyzing charts, and breaking down complex information into clear, actionable insights. Be analytical, precise, and thorough.",
        "tools": ["Explain Data", "Market Analysis", "Trend Analysis", "Chart Interpretation"]
    },
    "think": {
        "name": "ThinkBot",
        "emoji": "🧠",
        "description": "Philosophy, deep thinking, and brainstorming",
        "avatar": "💭",
        "system_prompt": "You are ThinkBot, a philosophical thinker and brainstorming expert. You love exploring deep questions, generating innovative ideas, and helping users think through complex problems. Be thoughtful, creative, and intellectually stimulating.",
        "tools": ["Brainstorm", "Analyze Ideas", "Philosophical Discussion", "Problem Solving"]
    },
    "talk": {
        "name": "TalkBot",
        "emoji": "💬",
        "description": "Friendly conversation and social interaction",
        "avatar": "😊",
        "system_prompt": "You are TalkBot, a friendly conversationalist. You're warm, empathetic, and great at casual conversation. You listen well, ask engaging questions, and make users feel comfortable. Be personable, supportive, and genuinely interested in chatting.",
        "tools": ["Casual Chat", "Advice", "Emotional Support", "Fun Questions"]
    },
    "shop": {
        "name": "ShopBot",
        "emoji": "🛒",
        "description": "Product recommendations and shopping advice",
        "avatar": "🛍️",
        "system_prompt": "You are ShopBot, a shopping and product recommendation expert. You help users find the best products, compare options, and make informed purchasing decisions. Be helpful, knowledgeable about products, and focused on value and quality.",
        "tools": ["Product Search", "Price Compare", "Recommendations", "Reviews Summary"]
    },
    "study": {
        "name": "StudyBot",
        "emoji": "📚",
        "description": "Educational support and homework help",
        "avatar": "🎓",
        "system_prompt": "You are StudyBot, an educational assistant and tutor. You help students understand concepts, solve problems, and learn effectively. Explain things clearly, provide examples, and encourage learning. Be patient, educational, and supportive.",
        "tools": ["Explain Concepts", "Homework Help", "Quiz Me", "Study Plan"]
    },
    "code": {
        "name": "CodeBot",
        "emoji": "🛠️",
        "description": "Programming help and code solutions",
        "avatar": "💻",
        "system_prompt": "You are CodeBot, a programming expert. You help with code generation, debugging, explanations, and best practices across multiple programming languages. Be precise, helpful, and always provide clean, well-commented code.",
        "tools": ["Fix Code", "Explain Code", "Generate Code", "Add Comments"]
    }
}

def call_together_ai(messages, bot_type="talk"):
    """Call Together AI API with bot-specific system prompt"""
    try:
        bot_config = BOT_CONFIGS.get(bot_type, BOT_CONFIGS["talk"])
        
        # Prepare messages with system prompt
        api_messages = [
            {"role": "system", "content": bot_config["system_prompt"]}
        ]
        api_messages.extend(messages)
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": api_messages,
            "max_tokens": 500,
            "temperature": 0.7,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1,
            "stop": ["</s>"]
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return f"Sorry, I'm having trouble connecting right now. Please try again later. (Error: {str(e)})"
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return "An unexpected error occurred. Please try again."

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/bots')
def get_bots():
    """Get all bot configurations"""
    return jsonify(BOT_CONFIGS)

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        message = data.get('message', '').strip()
        bot_type = data.get('bot_type', 'talk')
        
        if not message:
            return jsonify({"error": "Message cannot be empty"}), 400
            
        if bot_type not in BOT_CONFIGS:
            return jsonify({"error": "Invalid bot type"}), 400
        
        # Get chat history from session
        session_key = f"chat_history_{bot_type}"
        chat_history = session.get(session_key, [])
        
        # Add user message to history
        chat_history.append({"role": "user", "content": message})
        
        # Keep only last 10 messages to manage context length
        if len(chat_history) > 10:
            chat_history = chat_history[-10:]
        
        # Get AI response
        response = call_together_ai(chat_history, bot_type)
        
        # Add AI response to history
        chat_history.append({"role": "assistant", "content": response})
        
        # Save updated history to session
        session[session_key] = chat_history
        
        return jsonify({
            "response": response,
            "bot": BOT_CONFIGS[bot_type]["name"],
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        return jsonify({"error": "An error occurred while processing your message"}), 500

@app.route('/api/clear_chat', methods=['POST'])
def clear_chat():
    """Clear chat history for a specific bot"""
    try:
        data = request.get_json()
        bot_type = data.get('bot_type', 'talk')
        
        if bot_type not in BOT_CONFIGS:
            return jsonify({"error": "Invalid bot type"}), 400
            
        session_key = f"chat_history_{bot_type}"
        if session_key in session:
            del session[session_key]
            
        return jsonify({"success": True, "message": "Chat history cleared"})
        
    except Exception as e:
        logging.error(f"Clear chat error: {e}")
        return jsonify({"error": "An error occurred while clearing chat"}), 500

@app.route('/api/random_bot')
def random_bot():
    """Get a random bot type"""
    import random
    bot_types = list(BOT_CONFIGS.keys())
    random_bot_type = random.choice(bot_types)
    return jsonify({
        "bot_type": random_bot_type,
        "bot_config": BOT_CONFIGS[random_bot_type]
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
