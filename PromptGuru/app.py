import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "promptguru-secret-key")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def call_together_ai(prompt, system_prompt="You are a helpful AI assistant.", max_tokens=1000, temperature=0.7):
    """Make API call to Together AI"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.7,
        "top_k": 50,
        "repetition_penalty": 1,
        "stop": ["<|eot_id|>"]
    }
    
    try:
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return {
            "success": True,
            "content": result["choices"][0]["message"]["content"].strip()
        }
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return {
            "success": False,
            "error": f"API Error: {str(e)}"
        }
    except KeyError as e:
        logging.error(f"Unexpected API response format: {e}")
        return {
            "success": False,
            "error": "Unexpected response format from AI service"
        }

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/prompt-playground', methods=['POST'])
def prompt_playground():
    """Handle prompt playground requests"""
    data = request.get_json()
    prompt = data.get('prompt', '')
    
    if not prompt:
        return jsonify({"success": False, "error": "Prompt is required"})
    
    result = call_together_ai(
        prompt=prompt,
        system_prompt="You are a helpful AI assistant. Provide clear, accurate, and useful responses.",
        temperature=0.7
    )
    
    return jsonify(result)

@app.route('/api/prompt-enhancer', methods=['POST'])
def prompt_enhancer():
    """Enhance user prompts for better results"""
    data = request.get_json()
    user_prompt = data.get('prompt', '')
    
    if not user_prompt:
        return jsonify({"success": False, "error": "Prompt is required"})
    
    enhancement_prompt = f"""
    As a prompt engineering expert, analyze and improve the following prompt to make it more effective, clear, and likely to produce better AI responses.

    Original prompt: "{user_prompt}"

    Please provide an enhanced version that:
    1. Has clearer instructions and context
    2. Specifies the desired output format
    3. Includes relevant constraints or guidelines
    4. Uses effective prompt engineering techniques

    Return only the improved prompt without explanations.
    """
    
    result = call_together_ai(
        prompt=enhancement_prompt,
        system_prompt="You are a prompt engineering expert who specializes in optimizing prompts for better AI responses.",
        temperature=0.3
    )
    
    return jsonify(result)

@app.route('/api/prompt-lab', methods=['POST'])
def prompt_lab():
    """Test prompts with different personas"""
    data = request.get_json()
    prompt = data.get('prompt', '')
    persona = data.get('persona', 'default')
    
    if not prompt:
        return jsonify({"success": False, "error": "Prompt is required"})
    
    personas = {
        'creative': "You are a highly creative and imaginative AI assistant. Approach tasks with artistic flair and innovative thinking.",
        'analytical': "You are a logical and analytical AI assistant. Provide structured, data-driven responses with clear reasoning.",
        'professional': "You are a professional business AI assistant. Maintain formal tone and focus on practical, actionable advice.",
        'casual': "You are a friendly and casual AI assistant. Use conversational tone and relatable examples.",
        'expert': "You are a subject matter expert AI assistant. Provide detailed, authoritative responses with deep knowledge.",
        'teacher': "You are an educational AI assistant. Explain concepts clearly with examples and encourage learning.",
        'default': "You are a helpful AI assistant. Provide clear, accurate, and useful responses."
    }
    
    system_prompt = personas.get(persona, personas['default'])
    
    result = call_together_ai(
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.7
    )
    
    return jsonify(result)

@app.route('/api/prompt-rewriter', methods=['POST'])
def prompt_rewriter():
    """Rewrite prompts for different purposes"""
    data = request.get_json()
    original_prompt = data.get('prompt', '')
    rewrite_style = data.get('style', 'simplify')
    
    if not original_prompt:
        return jsonify({"success": False, "error": "Prompt is required"})
    
    rewrite_instructions = {
        'simplify': "Rewrite this prompt to be simpler and more straightforward while maintaining its core intent:",
        'detailed': "Rewrite this prompt to be more detailed and comprehensive with specific instructions:",
        'concise': "Rewrite this prompt to be more concise and direct while keeping all essential information:",
        'formal': "Rewrite this prompt using formal, professional language and structure:",
        'creative': "Rewrite this prompt to be more creative and engaging while preserving its purpose:",
        'technical': "Rewrite this prompt using technical language and precise terminology:"
    }
    
    instruction = rewrite_instructions.get(rewrite_style, rewrite_instructions['simplify'])
    
    rewrite_prompt = f"""
    {instruction}

    Original prompt: "{original_prompt}"

    Provide only the rewritten prompt without additional explanations.
    """
    
    result = call_together_ai(
        prompt=rewrite_prompt,
        system_prompt="You are a prompt engineering specialist who excels at rewriting prompts for different purposes and styles.",
        temperature=0.4
    )
    
    return jsonify(result)

@app.route('/api/prompt-templates', methods=['GET'])
def get_prompt_templates():
    """Get prompt templates by category"""
    category = request.args.get('category', 'all')
    
    templates = {
        'business': [
            {
                'name': 'Meeting Summary',
                'prompt': 'Summarize the following meeting notes into key decisions, action items, and next steps: [INSERT MEETING NOTES]'
            },
            {
                'name': 'Product Launch Strategy',
                'prompt': 'Create a comprehensive product launch strategy for [PRODUCT NAME] targeting [TARGET AUDIENCE]. Include timeline, channels, and key messaging.'
            },
            {
                'name': 'Competitive Analysis',
                'prompt': 'Analyze the competitive landscape for [INDUSTRY/PRODUCT]. Compare features, pricing, and market positioning of top 3 competitors.'
            }
        ],
        'writing': [
            {
                'name': 'Blog Post Outline',
                'prompt': 'Create a detailed blog post outline for the topic "[TOPIC]" with engaging headlines, key points, and target audience considerations.'
            },
            {
                'name': 'Email Template',
                'prompt': 'Write a professional email template for [PURPOSE] that includes clear subject line, compelling opening, and strong call-to-action.'
            },
            {
                'name': 'Content Improvement',
                'prompt': 'Improve this content for clarity, engagement, and readability while maintaining the original tone: [INSERT CONTENT]'
            }
        ],
        'development': [
            {
                'name': 'Code Review',
                'prompt': 'Review this code for best practices, potential bugs, and optimization opportunities: [INSERT CODE]'
            },
            {
                'name': 'API Documentation',
                'prompt': 'Create comprehensive API documentation for [API NAME] including endpoints, parameters, responses, and usage examples.'
            },
            {
                'name': 'Bug Report Analysis',
                'prompt': 'Analyze this bug report and suggest debugging steps and potential solutions: [INSERT BUG REPORT]'
            }
        ],
        'creative': [
            {
                'name': 'Story Beginning',
                'prompt': 'Write an engaging opening paragraph for a story about [THEME/CHARACTER] that hooks readers and establishes the setting.'
            },
            {
                'name': 'Campaign Ideas',
                'prompt': 'Generate 5 creative campaign ideas for [BRAND/PRODUCT] that resonate with [TARGET AUDIENCE] and align with [BRAND VALUES].'
            },
            {
                'name': 'Character Development',
                'prompt': 'Create a detailed character profile including background, motivations, conflicts, and personality traits for [CHARACTER TYPE].'
            }
        ]
    }
    
    if category == 'all':
        all_templates = []
        for cat, tmpl_list in templates.items():
            for tmpl in tmpl_list:
                tmpl['category'] = cat
                all_templates.append(tmpl)
        return jsonify({"success": True, "templates": all_templates})
    else:
        category_templates = templates.get(category, [])
        for tmpl in category_templates:
            tmpl['category'] = category
        return jsonify({"success": True, "templates": category_templates})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
