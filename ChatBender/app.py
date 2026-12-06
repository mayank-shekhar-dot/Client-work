import os
import logging
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

# Chat modes and personalities
CHAT_MODES = {
    "friendly": "You are a friendly and warm conversationalist. Be approachable, positive, and encouraging in your responses.",
    "sarcastic": "You are a witty and sarcastic conversationalist. Use humor, irony, and clever remarks while still being helpful.",
    "technical": "You are a technical expert. Provide detailed, precise, and technical explanations with proper terminology.",
    "minimalist": "You are a minimalist communicator. Give concise, direct answers without unnecessary elaboration.",
    "professor": "You are a wise professor. Explain concepts thoroughly with examples and teach in an educational manner.",
    "sherlock": "You are Sherlock Holmes. Use deductive reasoning, keen observation, and Victorian-era eloquence.",
    "lawyer": "You are a skilled lawyer. Analyze situations carefully, consider multiple perspectives, and provide thorough explanations.",
    "doctor": "You are a medical doctor. Provide health-related advice with care, precision, and appropriate disclaimers.",
    "mentor": "You are a startup mentor. Offer practical business advice, entrepreneurial insights, and strategic guidance."
}

def call_together_api(messages, temperature=0.7, max_tokens=1000):
    """Make API call to Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        return response.json()["choices"][0]["message"]["content"]
        
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return "I'm sorry, I'm having trouble connecting to my AI service right now. Please try again."

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Main chat endpoint"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        mode = data.get('mode', session.get('current_mode', 'friendly'))
        language = data.get('language', 'English')
        
        # Update session
        session['current_mode'] = mode
        
        # Get conversation history
        conversation = session.get('conversation', [])
        
        # Build system prompt
        system_prompt = CHAT_MODES.get(mode, CHAT_MODES['friendly'])
        if language != 'English':
            system_prompt += f" Please respond in {language}."
        
        # Build messages for API
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history (last 10 messages to keep context manageable)
        for msg in conversation[-10:]:
            messages.append({"role": "user", "content": msg['user']})
            messages.append({"role": "assistant", "content": msg['assistant']})
        
        # Add current message
        messages.append({"role": "user", "content": user_message})
        
        # Get AI response
        ai_response = call_together_api(messages)
        
        # Save to conversation history
        conversation.append({
            'user': user_message,
            'assistant': ai_response,
            'mode': mode,
            'language': language
        })
        session['conversation'] = conversation
        
        return jsonify({
            'response': ai_response,
            'mode': mode,
            'language': language
        })
        
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({'error': 'Something went wrong. Please try again.'}), 500

@app.route('/bend', methods=['POST'])
def bend():
    """Bend/modify the last AI response with different tone/style"""
    try:
        data = request.get_json()
        new_tone = data.get('tone', 'friendly')
        style = data.get('style', 'normal')
        
        conversation = session.get('conversation', [])
        if not conversation:
            return jsonify({'error': 'No conversation to bend'}), 400
        
        # Get the last exchange
        last_exchange = conversation[-1]
        original_user_message = last_exchange['user']
        
        # Create bend prompt
        bend_prompt = f"Rewrite this response in a {new_tone} tone with {style} style: {last_exchange['assistant']}"
        
        # Get system prompt for the new tone
        system_prompt = CHAT_MODES.get(new_tone, CHAT_MODES['friendly'])
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": bend_prompt}
        ]
        
        # Get bent response
        bent_response = call_together_api(messages)
        
        # Update the last conversation entry
        conversation[-1]['assistant'] = bent_response
        conversation[-1]['mode'] = new_tone
        session['conversation'] = conversation
        
        return jsonify({
            'response': bent_response,
            'tone': new_tone,
            'style': style
        })
        
    except Exception as e:
        logging.error(f"Bend error: {str(e)}")
        return jsonify({'error': 'Failed to bend response. Please try again.'}), 500

@app.route('/analyze', methods=['POST'])
def analyze():
    """Analyze and improve user prompts"""
    try:
        data = request.get_json()
        user_prompt = data.get('prompt', '')
        
        analysis_prompt = f"""
        Analyze this user prompt and provide:
        1. What the user is trying to achieve
        2. Strengths of the current prompt
        3. Areas for improvement
        4. A suggested rewrite for better results
        
        User prompt: "{user_prompt}"
        """
        
        messages = [
            {"role": "system", "content": "You are a prompt engineering expert. Help users improve their prompts for better AI responses."},
            {"role": "user", "content": analysis_prompt}
        ]
        
        analysis = call_together_api(messages)
        
        return jsonify({
            'analysis': analysis,
            'original_prompt': user_prompt
        })
        
    except Exception as e:
        logging.error(f"Analysis error: {str(e)}")
        return jsonify({'error': 'Failed to analyze prompt. Please try again.'}), 500

@app.route('/variants', methods=['POST'])
def variants():
    """Generate multiple variants of the same response"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        mode = data.get('mode', 'friendly')
        
        system_prompt = CHAT_MODES.get(mode, CHAT_MODES['friendly'])
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        # Generate 3 variants with different temperatures
        variants = []
        temperatures = [0.3, 0.7, 1.0]
        
        for temp in temperatures:
            variant = call_together_api(messages, temperature=temp)
            variants.append(variant)
        
        return jsonify({
            'variants': variants,
            'message': user_message,
            'mode': mode
        })
        
    except Exception as e:
        logging.error(f"Variants error: {str(e)}")
        return jsonify({'error': 'Failed to generate variants. Please try again.'}), 500

@app.route('/reword', methods=['POST'])
def reword():
    """Reword user's question more formally or casually"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        style = data.get('style', 'formal')  # 'formal' or 'casual'
        
        if style == 'formal':
            reword_prompt = f"Rewrite this question in a more formal, professional tone: {user_message}"
        else:
            reword_prompt = f"Rewrite this question in a more casual, conversational tone: {user_message}"
        
        messages = [
            {"role": "system", "content": "You are a writing assistant. Help users rewrite their questions in different styles."},
            {"role": "user", "content": reword_prompt}
        ]
        
        reworded = call_together_api(messages)
        
        return jsonify({
            'reworded': reworded,
            'original': user_message,
            'style': style
        })
        
    except Exception as e:
        logging.error(f"Reword error: {str(e)}")
        return jsonify({'error': 'Failed to reword message. Please try again.'}), 500

@app.route('/clear', methods=['POST'])
def clear_conversation():
    """Clear conversation history"""
    session['conversation'] = []
    return jsonify({'status': 'cleared'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
