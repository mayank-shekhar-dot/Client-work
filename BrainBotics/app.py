import os
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "brainbotics-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def make_together_request(messages, max_tokens=1000, temperature=0.7):
    """Make a request to Together AI API"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.9,
        "top_k": 50,
        "repetition_penalty": 1.1,
        "stop": ["</s>", "[INST]", "[/INST]"]
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API request failed: {e}")
        return f"API Error: {str(e)}"
    except KeyError as e:
        logging.error(f"Unexpected API response format: {e}")
        return "Error: Unexpected response format from AI service"
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"Unexpected error: {str(e)}"

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat requests"""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({"error": "Message is required"}), 400
        
        user_message = data['message']
        chat_history = data.get('history', [])
        tone = data.get('tone', 'helpful')
        
        # Build conversation context
        messages = [
            {
                "role": "system",
                "content": f"You are BrainBotics, an intelligent AI assistant. Be {tone}, helpful, and engaging. Maintain context from previous messages in the conversation."
            }
        ]
        
        # Add chat history
        for msg in chat_history[-10:]:  # Keep last 10 messages for context
            messages.append({"role": msg['role'], "content": msg['content']})
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        response = make_together_request(messages, max_tokens=800, temperature=0.8)
        
        return jsonify({
            "response": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        return jsonify({"error": f"Chat processing failed: {str(e)}"}), 500

@app.route('/api/generate-text', methods=['POST'])
def generate_text():
    """Handle text generation requests"""
    try:
        data = request.get_json()
        if not data or 'prompt' not in data:
            return jsonify({"error": "Prompt is required"}), 400
        
        prompt = data['prompt']
        tone = data.get('tone', 'professional')
        length = data.get('length', 'medium')
        
        # Map length to token counts
        length_mapping = {
            'short': 200,
            'medium': 500,
            'long': 1000
        }
        max_tokens = length_mapping.get(length, 500)
        
        # Create tone-specific system message
        tone_prompts = {
            'professional': "Write in a professional, formal tone suitable for business communication.",
            'casual': "Write in a casual, friendly, and conversational tone.",
            'creative': "Write in a creative, imaginative, and engaging tone with vivid descriptions.",
            'technical': "Write in a technical, precise, and detailed tone with accurate terminology."
        }
        
        messages = [
            {
                "role": "system",
                "content": f"You are a professional content generator. {tone_prompts.get(tone, tone_prompts['professional'])} Generate high-quality content based on the user's request."
            },
            {
                "role": "user",
                "content": f"Generate {length} content about: {prompt}"
            }
        ]
        
        response = make_together_request(messages, max_tokens=max_tokens, temperature=0.7)
        
        return jsonify({
            "generated_text": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Text generation error: {e}")
        return jsonify({"error": f"Text generation failed: {str(e)}"}), 500

@app.route('/api/generate-prompt', methods=['POST'])
def generate_prompt():
    """Handle prompt generation requests"""
    try:
        data = request.get_json()
        if not data or 'topic' not in data:
            return jsonify({"error": "Topic is required"}), 400
        
        topic = data['topic']
        category = data.get('category', 'general')
        
        messages = [
            {
                "role": "system",
                "content": "You are an expert prompt engineer. Create optimized, detailed prompts for AI systems that will produce high-quality results. Include specific instructions, context, and desired output format."
            },
            {
                "role": "user",
                "content": f"Create an optimized AI prompt for the topic: '{topic}' in the category: '{category}'. The prompt should be clear, specific, and designed to get the best possible AI response."
            }
        ]
        
        response = make_together_request(messages, max_tokens=600, temperature=0.6)
        
        return jsonify({
            "generated_prompt": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Prompt generation error: {e}")
        return jsonify({"error": f"Prompt generation failed: {str(e)}"}), 500

@app.route('/api/brainstorm', methods=['POST'])
def brainstorm():
    """Handle brainstorming requests"""
    try:
        data = request.get_json()
        if not data or 'topic' not in data:
            return jsonify({"error": "Topic is required"}), 400
        
        topic = data['topic']
        idea_count = data.get('count', 5)
        
        messages = [
            {
                "role": "system",
                "content": "You are a creative brainstorming assistant. Generate innovative, practical, and diverse ideas. Return your response in valid JSON format with an array of ideas, each containing 'title', 'description', and 'category' fields."
            },
            {
                "role": "user",
                "content": f"Brainstorm {idea_count} creative and practical ideas related to: '{topic}'. Format your response as a JSON object with an 'ideas' array."
            }
        ]
        
        response = make_together_request(messages, max_tokens=800, temperature=0.9)
        
        return jsonify({
            "brainstorm_result": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Brainstorming error: {e}")
        return jsonify({"error": f"Brainstorming failed: {str(e)}"}), 500

@app.route('/api/code-helper', methods=['POST'])
def code_helper():
    """Handle code assistance requests"""
    try:
        data = request.get_json()
        if not data or 'code_request' not in data:
            return jsonify({"error": "Code request is required"}), 400
        
        code_request = data['code_request']
        code_snippet = data.get('code', '')
        action = data.get('action', 'explain')  # explain, generate, improve
        
        action_prompts = {
            'explain': f"Explain the following code in detail, including what it does, how it works, and any potential improvements:\n\n{code_snippet}",
            'generate': f"Generate clean, well-commented code for: {code_request}",
            'improve': f"Improve the following code by making it more efficient, readable, and following best practices:\n\n{code_snippet}"
        }
        
        messages = [
            {
                "role": "system",
                "content": "You are an expert programming assistant. Provide clear explanations, write clean code with comments, and offer helpful tips and best practices. Always include explanations with your code."
            },
            {
                "role": "user",
                "content": action_prompts.get(action, code_request)
            }
        ]
        
        response = make_together_request(messages, max_tokens=1000, temperature=0.3)
        
        return jsonify({
            "code_result": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Code helper error: {e}")
        return jsonify({"error": f"Code assistance failed: {str(e)}"}), 500

@app.route('/api/toolbox', methods=['POST'])
def toolbox():
    """Handle toolbox utility requests"""
    try:
        data = request.get_json()
        if not data or 'text' not in data or 'tool' not in data:
            return jsonify({"error": "Text and tool type are required"}), 400
        
        text = data['text']
        tool = data['tool']
        
        tool_prompts = {
            'summarize': f"Provide a clear, concise summary of the following text:\n\n{text}",
            'paraphrase': f"Paraphrase the following text while maintaining its original meaning:\n\n{text}",
            'grammar': f"Fix any grammar, spelling, and punctuation errors in the following text:\n\n{text}"
        }
        
        if tool not in tool_prompts:
            return jsonify({"error": "Invalid tool type"}), 400
        
        messages = [
            {
                "role": "system",
                "content": f"You are a text processing assistant specializing in {tool}ing. Provide accurate, helpful results."
            },
            {
                "role": "user",
                "content": tool_prompts[tool]
            }
        ]
        
        response = make_together_request(messages, max_tokens=600, temperature=0.3)
        
        return jsonify({
            "result": response,
            "status": "success"
        })
        
    except Exception as e:
        logging.error(f"Toolbox error: {e}")
        return jsonify({"error": f"Toolbox operation failed: {str(e)}"}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
