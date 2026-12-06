import os
import json
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "ai-builder-zone-secret")

# Initialize Together AI client
together_client = together.Together(
    api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
)

# Available models
AVAILABLE_MODELS = [
    "mistralai/Mixtral-8x7B-Instruct-v0.1",

    "meta-llama/Llama-3-8b-chat-hf",

]

# Tool templates
TOOL_TEMPLATES = {
    "code_generator": {
        "name": "Code Generator",
        "description": "Generate code in various programming languages",
        "prompt_template": "Generate {language} code for: {task}. Include comments and follow best practices.",
        "fields": ["language", "task"]
    },
    "email_writer": {
        "name": "Email Writer",
        "description": "Write professional emails with specified tone",
        "prompt_template": "Write a {tone} email about: {subject}. Target audience: {audience}.",
        "fields": ["tone", "subject", "audience"]
    },
    "quiz_maker": {
        "name": "Quiz Maker",
        "description": "Create quizzes on any topic",
        "prompt_template": "Create a {difficulty} quiz with {num_questions} questions about {topic}. Include answers.",
        "fields": ["difficulty", "num_questions", "topic"]
    },
    "blog_writer": {
        "name": "Blog Writer",
        "description": "Write engaging blog posts",
        "prompt_template": "Write a {word_count} word blog post about {topic} in a {tone} tone. Include an engaging introduction and conclusion.",
        "fields": ["word_count", "topic", "tone"]
    },
    "social_media": {
        "name": "Social Media Creator",
        "description": "Create social media content",
        "prompt_template": "Create a {platform} post about {topic} with {style} style. Include relevant hashtags.",
        "fields": ["platform", "topic", "style"]
    },
    "chatbot_trainer": {
        "name": "Chatbot Trainer",
        "description": "Create chatbot responses and training data",
        "prompt_template": "Create a chatbot that {purpose}. Generate conversation flows and responses for common scenarios.",
        "fields": ["purpose"]
    }
}

# Bot personas
BOT_PERSONAS = {
    "assistant": "You are a helpful and professional assistant.",
    "teacher": "You are a knowledgeable and patient teacher who explains concepts clearly.",
    "creative": "You are a creative and imaginative assistant who thinks outside the box.",
    "technical": "You are a technical expert who provides detailed and accurate information.",
    "friendly": "You are a warm and friendly assistant who uses casual language.",
    "formal": "You are a formal and professional assistant who maintains proper etiquette."
}

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/models')
def get_models():
    """Get available AI models"""
    return jsonify({"models": AVAILABLE_MODELS})

@app.route('/api/templates')
def get_templates():
    """Get available tool templates"""
    return jsonify({"templates": TOOL_TEMPLATES})

@app.route('/api/personas')
def get_personas():
    """Get available bot personas"""
    return jsonify({"personas": BOT_PERSONAS})

@app.route('/api/generate', methods=['POST'])
def generate_content():
    """Generate content using Together AI"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '')
        model = data.get('model', AVAILABLE_MODELS[0])
        temperature = float(data.get('temperature', 0.7))
        max_tokens = int(data.get('max_tokens', 1024))
        top_p = float(data.get('top_p', 0.9))
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        # Make API call to Together AI
        response = together_client.completions.create(
            model=model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stop=["</s>", "[/INST]"]
        )
        
        generated_text = response.choices[0].text.strip()
        
        return jsonify({
            "success": True,
            "generated_text": generated_text,
            "model": model,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error generating content: {str(e)}")
        return jsonify({"error": f"Failed to generate content: {str(e)}"}), 500

@app.route('/api/create-bot', methods=['POST'])
def create_bot():
    """Create a chatbot based on user specifications"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        bot_name = data.get('name', 'My Bot')
        bot_purpose = data.get('purpose', '')
        persona = data.get('persona', 'assistant')
        model = data.get('model', AVAILABLE_MODELS[0])
        
        if not bot_purpose:
            return jsonify({"error": "Bot purpose is required"}), 400
        
        # Create bot configuration prompt
        system_prompt = BOT_PERSONAS.get(persona, BOT_PERSONAS['assistant'])
        
        bot_prompt = f"""Create a comprehensive chatbot configuration for "{bot_name}".
        
Purpose: {bot_purpose}
Persona: {persona}

Generate a JSON configuration that includes:
1. System prompt
2. Sample conversation flows
3. Common user intents and responses
4. Fallback responses
5. Personality traits

Format as valid JSON."""
        
        # Generate bot configuration
        response = together_client.completions.create(
            model=model,
            prompt=bot_prompt,
            max_tokens=2048,
            temperature=0.7,
            top_p=0.9
        )
        
        bot_config = response.choices[0].text.strip()
        
        return jsonify({
            "success": True,
            "bot_name": bot_name,
            "bot_config": bot_config,
            "system_prompt": system_prompt,
            "model": model,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error creating bot: {str(e)}")
        return jsonify({"error": f"Failed to create bot: {str(e)}"}), 500

@app.route('/api/use-template', methods=['POST'])
def use_template():
    """Use a predefined template to generate content"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        template_id = data.get('template_id', '')
        fields = data.get('fields', {})
        model = data.get('model', AVAILABLE_MODELS[0])
        
        if template_id not in TOOL_TEMPLATES:
            return jsonify({"error": "Invalid template"}), 400
        
        template = TOOL_TEMPLATES[template_id]
        
        # Build prompt from template
        try:
            prompt = template['prompt_template'].format(**fields)
        except KeyError as e:
            return jsonify({"error": f"Missing required field: {str(e)}"}), 400
        
        # Generate content
        response = together_client.completions.create(
            model=model,
            prompt=prompt,
            max_tokens=1024,
            temperature=0.7,
            top_p=0.9
        )
        
        generated_text = response.choices[0].text.strip()
        
        return jsonify({
            "success": True,
            "template_name": template['name'],
            "generated_text": generated_text,
            "prompt": prompt,
            "model": model,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error using template: {str(e)}")
        return jsonify({"error": f"Failed to use template: {str(e)}"}), 500

@app.route('/api/test-prompt', methods=['POST'])
def test_prompt():
    """Test a prompt across multiple models"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '')
        models = data.get('models', [AVAILABLE_MODELS[0]])
        temperature = float(data.get('temperature', 0.7))
        max_tokens = int(data.get('max_tokens', 512))
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        results = []
        
        for model in models:
            try:
                response = together_client.completions.create(
                    model=model,
                    prompt=prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=0.9
                )
                
                results.append({
                    "model": model,
                    "response": response.choices[0].text.strip(),
                    "success": True
                })
                
            except Exception as e:
                results.append({
                    "model": model,
                    "error": str(e),
                    "success": False
                })
        
        return jsonify({
            "success": True,
            "results": results,
            "prompt": prompt,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error testing prompt: {str(e)}")
        return jsonify({"error": f"Failed to test prompt: {str(e)}"}), 500

@app.route('/api/export', methods=['POST'])
def export_content():
    """Export generated content in various formats"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        content = data.get('content', '')
        format_type = data.get('format', 'txt')
        filename = data.get('filename', 'export')
        
        if not content:
            return jsonify({"error": "Content is required"}), 400
        
        if format_type == 'json':
            export_data = {
                "content": content,
                "exported_at": datetime.now().isoformat(),
                "format": "json"
            }
            content_to_export = json.dumps(export_data, indent=2)
            mime_type = "application/json"
        else:
            content_to_export = content
            mime_type = "text/plain"
        
        return jsonify({
            "success": True,
            "content": content_to_export,
            "filename": f"{filename}.{format_type}",
            "mime_type": mime_type
        })
        
    except Exception as e:
        logging.error(f"Error exporting content: {str(e)}")
        return jsonify({"error": f"Failed to export content: {str(e)}"}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
