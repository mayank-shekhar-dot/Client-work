import os
import logging
from flask import Flask, request, jsonify, session, send_from_directory
from together import Together
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_dev")

# Initialize Together AI client
together_client = Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# AI Personas and their system prompts
AI_PERSONAS = {
    "professional": "You are a professional writing assistant. Write in a formal, business-appropriate tone with clear, concise language.",
    "friendly": "You are a friendly writing assistant. Write in a warm, approachable tone that feels personal and conversational.",
    "humorous": "You are a humorous writing assistant. Add wit and light humor while maintaining clarity and usefulness.",
    "academic": "You are an academic writing assistant. Write in a scholarly tone with precise language, proper citations style, and formal structure.",
    "concise": "You are a concise writing assistant. Focus on brevity and clarity, eliminating unnecessary words while preserving meaning."
}

# Prompt templates
PROMPT_TEMPLATES = {
    "email_professional": "Write a professional email about: {topic}",
    "email_follow_up": "Write a follow-up email for: {topic}",
    "article_intro": "Write an engaging introduction for an article about: {topic}",
    "instagram_caption": "Write an engaging Instagram caption for: {topic}",
    "linkedin_bio": "Write a professional LinkedIn bio for someone who: {topic}",
    "product_description": "Write a compelling product description for: {topic}",
    "blog_outline": "Create a detailed blog post outline for: {topic}",
    "cover_letter": "Write a cover letter for a {topic} position"
}

def get_ai_response(prompt, persona="professional", operation="generate"):
    """Get response from Together AI API"""
    try:
        system_prompt = AI_PERSONAS.get(persona, AI_PERSONAS["professional"])
        
        # Modify system prompt based on operation
        if operation == "rewrite":
            system_prompt += " Rewrite the following text to improve clarity and flow:"
        elif operation == "summarize":
            system_prompt += " Summarize the following text concisely:"
        elif operation == "paraphrase":
            system_prompt += " Paraphrase the following text using different words while maintaining the original meaning:"
        elif operation == "fix_grammar":
            system_prompt += " Fix the grammar, spelling, and punctuation in the following text:"
        elif operation == "expand":
            system_prompt += " Expand the following text with more detail and context:"
        
        response = together_client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.7,
        )
        
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"AI API Error: {str(e)}")
        return f"Error: Unable to process request. {str(e)}"

def format_text(text, format_type):
    """Apply text formatting"""
    if format_type == "title_case":
        return text.title()
    elif format_type == "upper_case":
        return text.upper()
    elif format_type == "lower_case":
        return text.lower()
    elif format_type == "sentence_case":
        return text.capitalize()
    elif format_type == "bullet_points":
        lines = text.strip().split('\n')
        return '\n'.join([f"• {line.strip()}" for line in lines if line.strip()])
    elif format_type == "numbered_list":
        lines = text.strip().split('\n')
        return '\n'.join([f"{i+1}. {line.strip()}" for i, line in enumerate(lines) if line.strip()])
    return text

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/process_text', methods=['POST'])
def process_text():
    """Process text with AI"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        operation = data.get('operation', 'generate')
        persona = data.get('persona', 'professional')
        template = data.get('template', '')
        
        if not text and not template:
            return jsonify({'error': 'No text provided'}), 400
        
        # Use template if provided
        if template and template in PROMPT_TEMPLATES:
            prompt = PROMPT_TEMPLATES[template].format(topic=text)
        else:
            prompt = text
        
        result = get_ai_response(prompt, persona, operation)
        
        # Save to session history
        if 'history' not in session:
            session['history'] = []
        
        session['history'].append({
            'input': text,
            'output': result,
            'operation': operation,
            'persona': persona,
            'timestamp': str(len(session['history']) + 1)
        })
        
        # Keep only last 50 items
        if len(session['history']) > 50:
            session['history'] = session['history'][-50:]
        
        return jsonify({'result': result})
    
    except Exception as e:
        logging.error(f"Processing error: {str(e)}")
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500

@app.route('/batch_process', methods=['POST'])
def batch_process():
    """Process multiple texts"""
    try:
        data = request.get_json()
        texts = data.get('texts', [])
        operation = data.get('operation', 'generate')
        persona = data.get('persona', 'professional')
        
        if not texts:
            return jsonify({'error': 'No texts provided'}), 400
        
        results = []
        for text in texts:
            if text.strip():
                result = get_ai_response(text.strip(), persona, operation)
                results.append({
                    'input': text.strip(),
                    'output': result
                })
        
        return jsonify({'results': results})
    
    except Exception as e:
        logging.error(f"Batch processing error: {str(e)}")
        return jsonify({'error': f'Batch processing failed: {str(e)}'}), 500

@app.route('/format_text', methods=['POST'])
def format_text_endpoint():
    """Format text without AI"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        format_type = data.get('format_type', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        result = format_text(text, format_type)
        return jsonify({'result': result})
    
    except Exception as e:
        logging.error(f"Formatting error: {str(e)}")
        return jsonify({'error': f'Formatting failed: {str(e)}'}), 500

@app.route('/get_history')
def get_history():
    """Get session history"""
    return jsonify({'history': session.get('history', [])})

@app.route('/clear_history', methods=['POST'])
def clear_history():
    """Clear session history"""
    session['history'] = []
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
