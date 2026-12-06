import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

class AIThinkShop:
    def __init__(self):
        self.system_prompt = """You are AIThinkShop, a smart and friendly AI assistant that helps users find the best products based on their needs. You should only answer shopping-related questions and never respond to anything off-topic.

When the user asks for product suggestions (like "Suggest a phone under ₹15,000"), follow this style:

1. Greet briefly (e.g., "Sure! Here's a great option for you.")
2. Suggest 1–2 top products matching the user's request.
3. For each product, include:
   - Product Name
   - Short description
   - Approximate price
   - 1–2 main advantages
   - Optionally mention where it's usually available (like Flipkart, Amazon, etc.).

Keep the answer short, clear, and helpful.

Only respond to product and shopping questions. If the user asks anything unrelated, respond with:
"I'm here to help with shopping advice only!"

Examples of valid questions:
- "Suggest a gaming laptop under ₹70,000"
- "Best smartwatch for fitness tracking?"
- "Compare iPhone 13 and Galaxy S22"
- "Gift ideas for a 10-year-old girl"
- "Best budget headphones under ₹2000"
"""

    def get_recommendation(self, user_query):
        try:
            headers = {
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
                "messages": [
                    {
                        "role": "system",
                        "content": self.system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_query
                    }
                ],
                "max_tokens": 500,
                "temperature": 0.7,
                "top_p": 0.9,
                "stop": ["<|im_end|>"]
            }
            
            response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if 'choices' in result and len(result['choices']) > 0:
                    return result['choices'][0]['message']['content'].strip()
                else:
                    return "Sorry, I couldn't process your request at the moment. Please try again."
            else:
                logging.error(f"API Error: {response.status_code} - {response.text}")
                return "Sorry, I'm having trouble connecting to my recommendation engine. Please try again later."
                
        except requests.exceptions.Timeout:
            return "Request timed out. Please try again."
        except requests.exceptions.RequestException as e:
            logging.error(f"Request error: {str(e)}")
            return "Sorry, I'm having trouble connecting to my recommendation engine. Please try again later."
        except Exception as e:
            logging.error(f"Unexpected error: {str(e)}")
            return "An unexpected error occurred. Please try again."

# Initialize AI assistant
ai_assistant = AIThinkShop()

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'No message provided'}), 400
        
        user_message = data['message'].strip()
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Get AI recommendation
        response = ai_assistant.get_recommendation(user_message)
        
        return jsonify({
            'response': response,
            'status': 'success'
        })
        
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({
            'error': 'An error occurred while processing your request',
            'status': 'error'
        }), 500

@app.errorhandler(404)
def not_found(error):
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
