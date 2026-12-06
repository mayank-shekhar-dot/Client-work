import os
import logging
import requests
import json
from flask import Flask, render_template_string, request, jsonify, send_from_directory

# Set up logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "neon_focus_timer_secret_key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Motivational quotes pool
MOTIVATIONAL_QUOTES = [
    "The way to get started is to quit talking and begin doing. - Walt Disney",
    "Focus on being productive instead of busy. - Tim Ferriss",
    "It is during our darkest moments that we must focus to see the light. - Aristotle",
    "The successful warrior is the average person with laser-like focus. - Bruce Lee",
    "Concentrate all your thoughts upon the work at hand. - Alexander Graham Bell",
    "Your future is created by what you do today, not tomorrow. - Robert Kiyosaki",
    "The key to success is to focus our conscious mind on things we desire. - Brian Tracy",
    "Deep work is the ability to focus without distraction. - Cal Newport",
    "Success is where preparation and opportunity meet. - Bobby Unser",
    "Don't watch the clock; do what it does. Keep going. - Sam Levenson"
]

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai-coach', methods=['POST'])
def ai_coach():
    """Handle AI coaching requests"""
    try:
        data = request.get_json()
        user_question = data.get('question', '')
        context = data.get('context', {})
        
        # Prepare the prompt for Together AI
        system_prompt = """You are a productivity and focus coach. Provide helpful, concise advice about focus, productivity, and overcoming procrastination. Keep responses under 100 words and actionable. Be encouraging and supportive."""
        
        user_prompt = f"""
        Question: {user_question}
        
        Context:
        - Current session type: {context.get('sessionType', 'unknown')}
        - Sessions completed today: {context.get('sessionsToday', 0)}
        - Current task: {context.get('currentTask', 'none specified')}
        
        Please provide practical advice.
        """
        
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 150,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=10)
        
        if response.status_code == 200:
            ai_response = response.json()
            advice = ai_response['choices'][0]['message']['content'].strip()
            return jsonify({'success': True, 'advice': advice})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                'success': False, 
                'advice': 'Take a deep breath and break your task into smaller, manageable chunks. Start with just 5 minutes of focused work.'
            })
            
    except Exception as e:
        logging.error(f"AI Coach error: {str(e)}")
        return jsonify({
            'success': False,
            'advice': 'Remember: progress over perfection. Start small, stay consistent, and celebrate every win along the way.'
        })

@app.route('/api/motivational-quote')
def get_motivational_quote():
    """Get a random motivational quote"""
    import random
    quote = random.choice(MOTIVATIONAL_QUOTES)
    return jsonify({'quote': quote})

@app.route('/api/distraction-tip')
def get_distraction_tip():
    """Get a distraction-blocking tip"""
    tips = [
        "🔕 Put your phone in another room",
        "🚫 Close unnecessary browser tabs",
        "🎧 Use noise-canceling headphones",
        "📝 Write down distracting thoughts to address later",
        "⏰ Use the 2-minute rule: if it takes less than 2 minutes, do it now or never",
        "🧘 Take 3 deep breaths and refocus",
        "💡 Ask yourself: 'Will this help me achieve my goal?'",
        "🎯 Remind yourself why this task matters",
        "🚀 Just start - action creates momentum",
        "🔄 Break the task into smaller steps"
    ]
    import random
    tip = random.choice(tips)
    return jsonify({'tip': tip})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
