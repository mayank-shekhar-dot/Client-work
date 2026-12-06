import os
import json
import time
import logging
from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
import requests
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# Configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-api-key")

# Model configurations
MODELS = {
    "mistralai/Mixtral-8x7B-Instruct-v0.1": {
        "name": "Mixtral 8x7B",
        "provider": "together",
        "max_tokens": 8192
    },
    "meta-llama/Llama-3-8b-chat-hf": {
        "name": "Llama 3 8B",
        "provider": "together",
        "max_tokens": 8192
    },
   
    }


# Prompt templates
TEMPLATES = {
    "coding": [
        {
            "name": "Code Review",
            "prompt": "Review the following code for bugs, security issues, and best practices:\n\n{code}\n\nProvide detailed feedback and suggestions for improvement.",
            "category": "coding"
        },
        {
            "name": "Code Explanation",
            "prompt": "Explain this code in simple terms:\n\n{code}\n\nBreak down what each part does and how it works together.",
            "category": "coding"
        },
        {
            "name": "Code Optimization",
            "prompt": "Optimize this code for better performance and readability:\n\n{code}\n\nProvide the optimized version with explanations.",
            "category": "coding"
        }
    ],
    "writing": [
        {
            "name": "Blog Post",
            "prompt": "Write a compelling blog post about {topic}. Include:\n- Engaging introduction\n- 3-5 main points\n- Practical examples\n- Call to action\n\nTarget audience: {audience}",
            "category": "writing"
        },
        {
            "name": "Email Template",
            "prompt": "Write a professional email for {purpose}:\n\nContext: {context}\nTone: {tone}\nKey points to cover: {points}",
            "category": "writing"
        },
        {
            "name": "Creative Story",
            "prompt": "Write a creative short story with these elements:\n- Setting: {setting}\n- Character: {character}\n- Conflict: {conflict}\n- Genre: {genre}\n\nMake it engaging and memorable.",
            "category": "writing"
        }
    ],
    "product": [
        {
            "name": "Product Description",
            "prompt": "Create a compelling product description for {product}:\n\nFeatures: {features}\nTarget audience: {audience}\nKey benefits: {benefits}\n\nMake it persuasive and SEO-friendly.",
            "category": "product"
        },
        {
            "name": "User Story",
            "prompt": "Write user stories for {feature}:\n\nUser persona: {persona}\nGoal: {goal}\nAcceptance criteria: {criteria}\n\nFormat as proper user stories with acceptance criteria.",
            "category": "product"
        },
        {
            "name": "Feature Requirements",
            "prompt": "Create detailed requirements for {feature}:\n\nObjective: {objective}\nConstraints: {constraints}\nSuccess metrics: {metrics}\n\nInclude functional and non-functional requirements.",
            "category": "product"
        }
    ],
    "research": [
        {
            "name": "Research Summary",
            "prompt": "Summarize this research topic: {topic}\n\nInclude:\n- Key findings\n- Methodology\n- Implications\n- Future research directions\n\nMake it accessible to {audience}.",
            "category": "research"
        },
        {
            "name": "Literature Review",
            "prompt": "Conduct a literature review on {topic}:\n\nFocus areas: {areas}\nTime period: {period}\nKey questions: {questions}\n\nProvide critical analysis and synthesis.",
            "category": "research"
        },
        {
            "name": "Data Analysis",
            "prompt": "Analyze this data and provide insights:\n\nData: {data}\nObjective: {objective}\nMetrics: {metrics}\n\nProvide statistical analysis and actionable recommendations.",
            "category": "research"
        }
    ]
}

def call_together_api(model, prompt, temperature=0.7, max_tokens=1000, top_p=0.9):
    """Call Together AI API"""
    url = "https://api.together.xyz/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "top_p": top_p
    }
    
    start_time = time.time()
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        response_time = time.time() - start_time
        
        return {
            "success": True,
            "response": result["choices"][0]["message"]["content"],
            "response_time": round(response_time, 2),
            "tokens_used": result.get("usage", {}).get("total_tokens", 0)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "response_time": round(time.time() - start_time, 2)
        }

def call_openai_api(model, prompt, temperature=0.7, max_tokens=1000, top_p=0.9):
    """Call OpenAI API"""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "top_p": top_p
    }
    
    start_time = time.time()
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        response_time = time.time() - start_time
        
        return {
            "success": True,
            "response": result["choices"][0]["message"]["content"],
            "response_time": round(response_time, 2),
            "tokens_used": result.get("usage", {}).get("total_tokens", 0)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "response_time": round(time.time() - start_time, 2)
        }

def generate_prompt_optimization(prompt):
    """Generate optimization suggestions for a prompt"""
    optimization_prompt = f"""
    Analyze this prompt and provide optimization suggestions:
    
    PROMPT: {prompt}
    
    Please provide:
    1. Clarity improvements
    2. Specificity enhancements
    3. Structure recommendations
    4. Potential issues to address
    
    Keep suggestions practical and actionable.
    """
    
    # Use Mixtral for optimization analysis
    result = call_together_api("mistralai/Mixtral-8x7B-Instruct-v0.1", optimization_prompt)
    return result

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/models')
def get_models():
    """Get available models"""
    return jsonify(MODELS)

@app.route('/api/templates')
def get_templates():
    """Get prompt templates"""
    return jsonify(TEMPLATES)

@app.route('/api/test-prompt', methods=['POST'])
def test_prompt():
    """Test a prompt with a specific model"""
    data = request.json
    model = data.get('model')
    prompt = data.get('prompt')
    temperature = float(data.get('temperature', 0.7))
    max_tokens = int(data.get('max_tokens', 1000))
    top_p = float(data.get('top_p', 0.9))
    
    if not model or not prompt:
        return jsonify({"success": False, "error": "Model and prompt are required"}), 400
    
    if model not in MODELS:
        return jsonify({"success": False, "error": "Invalid model"}), 400
    
    model_info = MODELS[model]
    
    if model_info["provider"] == "together":
        result = call_together_api(model, prompt, temperature, max_tokens, top_p)
    elif model_info["provider"] == "openai":
        result = call_openai_api(model, prompt, temperature, max_tokens, top_p)
    else:
        return jsonify({"success": False, "error": "Unsupported provider"}), 400
    
    return jsonify(result)

@app.route('/api/ab-test', methods=['POST'])
def ab_test():
    """Run A/B test with multiple models"""
    data = request.json
    models = data.get('models', [])
    prompt = data.get('prompt')
    temperature = float(data.get('temperature', 0.7))
    max_tokens = int(data.get('max_tokens', 1000))
    top_p = float(data.get('top_p', 0.9))
    
    if not models or not prompt:
        return jsonify({"success": False, "error": "Models and prompt are required"}), 400
    
    results = {}
    
    for model in models:
        if model not in MODELS:
            results[model] = {"success": False, "error": "Invalid model"}
            continue
        
        model_info = MODELS[model]
        
        if model_info["provider"] == "together":
            result = call_together_api(model, prompt, temperature, max_tokens, top_p)
        elif model_info["provider"] == "openai":
            result = call_openai_api(model, prompt, temperature, max_tokens, top_p)
        else:
            result = {"success": False, "error": "Unsupported provider"}
        
        results[model] = result
    
    return jsonify(results)

@app.route('/api/optimize-prompt', methods=['POST'])
def optimize_prompt():
    """Get optimization suggestions for a prompt"""
    data = request.json
    prompt = data.get('prompt')
    
    if not prompt:
        return jsonify({"success": False, "error": "Prompt is required"}), 400
    
    result = generate_prompt_optimization(prompt)
    return jsonify(result)

@app.route('/api/export-session', methods=['POST'])
def export_session():
    """Export current session data"""
    data = request.json
    export_format = data.get('format', 'json')
    session_data = data.get('data', {})
    
    if export_format == 'json':
        return jsonify({
            "success": True,
            "data": json.dumps(session_data, indent=2),
            "filename": f"promptsynth_session_{int(time.time())}.json"
        })
    elif export_format == 'txt':
        text_content = f"PromptSynth Session Export\n"
        text_content += f"Exported: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        for i, item in enumerate(session_data.get('history', []), 1):
            text_content += f"--- Test {i} ---\n"
            text_content += f"Model: {item.get('model', 'Unknown')}\n"
            text_content += f"Prompt: {item.get('prompt', '')}\n"
            text_content += f"Response: {item.get('response', '')}\n"
            text_content += f"Response Time: {item.get('response_time', 0)}s\n"
            text_content += f"Tokens Used: {item.get('tokens_used', 0)}\n\n"
        
        return jsonify({
            "success": True,
            "data": text_content,
            "filename": f"promptsynth_session_{int(time.time())}.txt"
        })
    else:
        return jsonify({"success": False, "error": "Invalid export format"}), 400

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
