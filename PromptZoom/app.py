import os
import logging
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import together
from datetime import datetime
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# Enable CORS for all routes
CORS(app)

# Initialize Together AI client
together_api_key = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
if together_api_key:
    together.api_key = together_api_key
    client = together.Together(api_key=together_api_key)
else:
    logger.warning("TOGETHER_API_KEY not found in environment variables")
    client = None

# Prompt templates
PROMPT_TEMPLATES = {
    "blog_post": {
        "name": "Blog Post",
        "template": "Write a comprehensive blog post about [TOPIC]. Include an engaging introduction, well-structured body paragraphs with subheadings, and a compelling conclusion. Target audience: [AUDIENCE]. Tone: [TONE]. Word count: approximately [WORD_COUNT] words.",
        "placeholders": ["TOPIC", "AUDIENCE", "TONE", "WORD_COUNT"]
    },
    "code": {
        "name": "Code Generation",
        "template": "Generate clean, well-commented [LANGUAGE] code for [TASK]. Include proper error handling, follow best practices, and add explanatory comments. Requirements: [REQUIREMENTS]. Output format: [FORMAT].",
        "placeholders": ["LANGUAGE", "TASK", "REQUIREMENTS", "FORMAT"]
    },
    "marketing": {
        "name": "Marketing Copy",
        "template": "Create compelling marketing copy for [PRODUCT/SERVICE]. Target audience: [AUDIENCE]. Key benefits: [BENEFITS]. Call-to-action: [CTA]. Tone: [TONE]. Platform: [PLATFORM].",
        "placeholders": ["PRODUCT/SERVICE", "AUDIENCE", "BENEFITS", "CTA", "TONE", "PLATFORM"]
    },
    "story": {
        "name": "Creative Story",
        "template": "Write a creative story about [THEME]. Setting: [SETTING]. Main character: [CHARACTER]. Conflict: [CONFLICT]. Genre: [GENRE]. Length: [LENGTH]. Include dialogue and vivid descriptions.",
        "placeholders": ["THEME", "SETTING", "CHARACTER", "CONFLICT", "GENRE", "LENGTH"]
    },
    "email": {
        "name": "Professional Email",
        "template": "Compose a professional email about [SUBJECT]. Recipient: [RECIPIENT]. Purpose: [PURPOSE]. Key points: [KEY_POINTS]. Tone: [TONE]. Include appropriate greeting and closing.",
        "placeholders": ["SUBJECT", "RECIPIENT", "PURPOSE", "KEY_POINTS", "TONE"]
    },
    "social_media": {
        "name": "Social Media Post",
        "template": "Create an engaging social media post about [TOPIC]. Platform: [PLATFORM]. Target audience: [AUDIENCE]. Include relevant hashtags. Tone: [TONE]. Call-to-action: [CTA].",
        "placeholders": ["TOPIC", "PLATFORM", "AUDIENCE", "TONE", "CTA"]
    }
}

def estimate_tokens(text):
    """Estimate token count for a given text"""
    # Rough estimation: 1 token ≈ 4 characters for English text
    return len(text) // 4

def estimate_cost(tokens):
    """Estimate cost based on Together AI pricing"""
    # Together AI pricing varies by model, using approximate rates
    # This is a rough estimate - actual costs may vary
    cost_per_1k_tokens = 0.0008  # Example rate
    return (tokens / 1000) * cost_per_1k_tokens

def analyze_prompt_quality(prompt):
    """Analyze prompt quality and provide scoring"""
    score = 0
    feedback = []
    
    # Length check
    if len(prompt) < 10:
        feedback.append("Prompt is too short. Consider adding more context.")
    elif len(prompt) > 2000:
        feedback.append("Prompt is quite long. Consider breaking it down.")
        score += 5
    else:
        score += 20
    
    # Clarity checks
    if any(word in prompt.lower() for word in ['please', 'kindly', 'thank you']):
        score += 10
        feedback.append("Good use of polite language.")
    
    # Specificity checks
    if any(word in prompt.lower() for word in ['specific', 'detailed', 'example']):
        score += 15
        feedback.append("Good specificity in requirements.")
    
    # Structure checks
    if any(char in prompt for char in ['1.', '2.', '-', '*']):
        score += 10
        feedback.append("Well-structured with clear points.")
    
    # Context checks
    if any(word in prompt.lower() for word in ['context', 'background', 'audience']):
        score += 15
        feedback.append("Good context provided.")
    
    # Avoid vague terms
    vague_terms = ['good', 'nice', 'awesome', 'cool', 'stuff', 'things']
    if any(term in prompt.lower() for term in vague_terms):
        score -= 5
        feedback.append("Consider replacing vague terms with more specific language.")
    
    # Ensure minimum score
    score = max(0, min(100, score))
    
    if score >= 80:
        overall = "Excellent"
    elif score >= 60:
        overall = "Good"
    elif score >= 40:
        overall = "Fair"
    else:
        overall = "Needs Improvement"
    
    return {
        "score": score,
        "overall": overall,
        "feedback": feedback
    }

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/enhance-prompt', methods=['POST'])
def enhance_prompt():
    """Enhance/rewrite a prompt for better clarity and effectiveness"""
    try:
        data = request.get_json()
        original_prompt = data.get('prompt', '')
        enhancement_type = data.get('type', 'clarity')  # clarity, creativity, specificity
        
        if not original_prompt:
            return jsonify({'error': 'No prompt provided'}), 400
            
        if not client:
            return jsonify({'error': 'Together AI API key not configured'}), 500
        
        # Enhancement prompts based on type
        enhancement_prompts = {
            'clarity': f"Rewrite this prompt to be clearer, more specific, and easier to understand while maintaining its original intent:\n\n{original_prompt}",
            'creativity': f"Enhance this prompt to be more creative, engaging, and likely to produce interesting results:\n\n{original_prompt}",
            'specificity': f"Make this prompt more specific and detailed, adding context and clear requirements:\n\n{original_prompt}"
        }
        
        system_prompt = enhancement_prompts.get(enhancement_type, enhancement_prompts['clarity'])
        
        response = client.completions.create(
            model="meta-llama/Llama-2-7b-chat-hf",
            prompt=system_prompt,
            max_tokens=500,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1
        )
        
        enhanced_prompt = response.choices[0].text.strip()
        
        # Calculate tokens and cost
        tokens_used = estimate_tokens(system_prompt + enhanced_prompt)
        estimated_cost = estimate_cost(tokens_used)
        
        return jsonify({
            'enhanced_prompt': enhanced_prompt,
            'tokens_used': tokens_used,
            'estimated_cost': estimated_cost,
            'enhancement_type': enhancement_type
        })
        
    except Exception as e:
        logger.error(f"Error enhancing prompt: {str(e)}")
        return jsonify({'error': f'Failed to enhance prompt: {str(e)}'}), 500

@app.route('/api/analyze-prompt', methods=['POST'])
def analyze_prompt():
    """Analyze prompt quality and provide feedback"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        
        if not prompt:
            return jsonify({'error': 'No prompt provided'}), 400
        
        analysis = analyze_prompt_quality(prompt)
        
        return jsonify(analysis)
        
    except Exception as e:
        logger.error(f"Error analyzing prompt: {str(e)}")
        return jsonify({'error': f'Failed to analyze prompt: {str(e)}'}), 500

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """Get available prompt templates"""
    return jsonify(PROMPT_TEMPLATES)

@app.route('/api/test-prompt', methods=['POST'])
def test_prompt():
    """Test a prompt with Together AI and get response"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        model = data.get('model', 'meta-llama/Llama-2-7b-chat-hf')
        max_tokens = data.get('max_tokens', 500)
        temperature = data.get('temperature', 0.7)
        
        if not prompt:
            return jsonify({'error': 'No prompt provided'}), 400
            
        if not client:
            return jsonify({'error': 'Together AI API key not configured'}), 500
        
        response = client.completions.create(
            model=model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=0.9,
            repetition_penalty=1.1
        )
        
        generated_text = response.choices[0].text.strip()
        
        # Calculate tokens and cost
        total_tokens = estimate_tokens(prompt + generated_text)
        estimated_cost = estimate_cost(total_tokens)
        
        return jsonify({
            'response': generated_text,
            'tokens_used': total_tokens,
            'estimated_cost': estimated_cost,
            'model': model
        })
        
    except Exception as e:
        logger.error(f"Error testing prompt: {str(e)}")
        return jsonify({'error': f'Failed to test prompt: {str(e)}'}), 500

@app.route('/api/estimate-tokens', methods=['POST'])
def estimate_tokens_endpoint():
    """Estimate tokens and cost for a given text"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        tokens = estimate_tokens(text)
        cost = estimate_cost(tokens)
        
        return jsonify({
            'tokens': tokens,
            'estimated_cost': cost,
            'text_length': len(text)
        })
        
    except Exception as e:
        logger.error(f"Error estimating tokens: {str(e)}")
        return jsonify({'error': f'Failed to estimate tokens: {str(e)}'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'together_ai_configured': bool(client)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
