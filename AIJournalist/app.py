import os
import logging
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Enable CORS for all routes
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_ui():
    return send_from_directory('templates', 'index.html')

@app.route('/generate-article', methods=['POST'])
def generate_article():
    """Generate a news article using Together AI API"""
    try:
        # Get the topic from the request
        data = request.get_json()
        topic = data.get('topic', '').strip()
        
        if not topic:
            return jsonify({'error': 'Topic is required'}), 400
        
        if not TOGETHER_API_KEY:
            return jsonify({'error': 'Together AI API key not configured'}), 500
        
        # Prepare the prompt for Together AI
        prompt = f"""You are a professional journalist assistant.  
Generate a high-quality news article based on the following topic or headline: "{topic}"

The output should include:
- Headline
- Subheading  
- Full article (300-500 words)
- 3 key bullet points summary
- A suggested category (e.g., Technology, Health, Politics)
- 3 related keywords (for SEO tagging)

Keep the tone clear, objective, and journalistic.  
Only return a clean JSON object in this format:
{{
  "headline": "...",
  "subheading": "...",
  "summary": ["...", "...", "..."],
  "article": "...",
  "category": "...",
  "keywords": ["...", "...", "..."]
}}"""

        # Prepare the request to Together AI
        headers = {
            'Authorization': f'Bearer {TOGETHER_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        # Make the API call
        app.logger.debug(f"Making API call to Together AI for topic: {topic}")
        response = requests.post(TOGETHER_API_URL, json=payload, headers=headers)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': f'API request failed: {response.status_code}'}), 500
        
        response_data = response.json()
        
        # Extract the generated content
        if 'choices' not in response_data or not response_data['choices']:
            app.logger.error("Invalid API response format")
            return jsonify({'error': 'Invalid API response format'}), 500
        
        generated_content = response_data['choices'][0]['message']['content']
        
        # Try to parse the JSON response from the AI
        try:
            import json
            # Clean up the response to extract JSON
            json_start = generated_content.find('{')
            json_end = generated_content.rfind('}') + 1
            if json_start != -1 and json_end != -1:
                json_content = generated_content[json_start:json_end]
                article_data = json.loads(json_content)
            else:
                raise ValueError("No JSON found in response")
        except (json.JSONDecodeError, ValueError) as e:
            app.logger.error(f"Failed to parse JSON from AI response: {e}")
            # Fallback: create a structured response from the raw content
            article_data = {
                "headline": f"Article about {topic}",
                "subheading": "Generated content",
                "summary": ["Key point 1", "Key point 2", "Key point 3"],
                "article": generated_content,
                "category": "General",
                "keywords": [topic.lower(), "news", "article"]
            }
        
        app.logger.debug("Successfully generated article")
        return jsonify(article_data)
        
    except Exception as e:
        app.logger.error(f"Error generating article: {str(e)}")
        return jsonify({'error': 'Internal server error occurred'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
