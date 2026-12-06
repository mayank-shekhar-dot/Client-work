import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from together import Together
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "promptly-one-secret-key")

# Initialize Together AI client
together_client = Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# Model configurations
MODELS = {
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1", 
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
}

# Prompt templates
PROMPT_TEMPLATES = {
    "seo_blog": "Write a comprehensive SEO-optimized blog post about [TOPIC]. Include: compelling title, meta description, headers (H1, H2, H3), keyword integration, and engaging content that provides value to readers.",
    "support_email": "Write a professional customer support email response addressing [ISSUE]. Be empathetic, provide clear solutions, and maintain a friendly tone while ensuring the customer feels heard and valued.",
    "code_comment": "Generate clear, comprehensive code comments for the following code: [CODE]. Explain the purpose, parameters, return values, and any complex logic in a way that helps other developers understand the implementation.",
    "creative_story": "Write a creative short story about [THEME]. Include vivid descriptions, compelling characters, and an engaging plot with a satisfying conclusion. Make it imaginative and emotionally resonant.",
    "technical_explanation": "Explain [TECHNICAL_CONCEPT] in a clear, accessible way. Break down complex ideas into digestible parts, use analogies where helpful, and provide practical examples to illustrate key points.",
    "marketing_copy": "Create compelling marketing copy for [PRODUCT/SERVICE]. Focus on benefits over features, address pain points, include a strong call-to-action, and make it persuasive yet authentic."
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')
    
@app.route('/generate', methods=['POST'])
def generate_response():
    """Generate AI response using Together AI API"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '').strip()
        task_type = data.get('task_type', 'chat').lower()
        action = data.get('action', 'generate')  # generate, optimize, compare_a, compare_b
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        # Validate task type
        if task_type not in MODELS:
            return jsonify({"error": f"Invalid task type. Must be one of: {', '.join(MODELS.keys())}"}), 400
        
        # Get the appropriate model
        model = MODELS[task_type]
        
        # Process based on action type
        if action == 'optimize':
            optimized_prompt = optimize_prompt(prompt, task_type)
            return jsonify({
                "response": optimized_prompt,
                "model": model,
                "action": "optimize"
            })
        
        # Generate response using Together AI
        response = together_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": get_system_prompt(task_type)},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2048,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1
        )
        
        ai_response = response.choices[0].message.content.strip()
        
        return jsonify({
            "response": ai_response,
            "model": model,
            "action": action
        })
        
    except Exception as e:
        logging.error(f"Error in generate_response: {str(e)}")
        return jsonify({"error": f"Failed to generate response: {str(e)}"}), 500

def get_system_prompt(task_type):
    """Get system prompt based on task type"""
    system_prompts = {
        "chat": "You are a helpful, knowledgeable, and friendly AI assistant. Provide clear, accurate, and engaging responses while maintaining a conversational tone.",
        "text": "You are a skilled writer and content creator. Generate high-quality, well-structured text that is engaging, informative, and tailored to the user's needs.",
        "code": "You are an expert software developer and programming assistant. Provide clean, efficient, well-documented code with explanations. Follow best practices and include relevant comments."
    }
    return system_prompts.get(task_type, system_prompts["chat"])

def optimize_prompt(original_prompt, task_type):
    """Optimize the user's prompt to make it more effective"""
    optimization_prompt = f"""
    You are a prompt engineering expert. Your task is to improve the following prompt to make it more effective, specific, and likely to generate better results from an AI model.

    Original prompt: "{original_prompt}"
    Task type: {task_type}

    Please provide an optimized version that:
    1. Is more specific and detailed
    2. Includes relevant context
    3. Uses clear, actionable language
    4. Incorporates best practices for {task_type} tasks
    5. Maintains the original intent while enhancing clarity

    Return only the optimized prompt, without explanations.
    """
    
    try:
        response = together_client.chat.completions.create(
            model=MODELS[task_type],
            messages=[
                {"role": "system", "content": "You are a prompt engineering expert focused on optimization."},
                {"role": "user", "content": optimization_prompt}
            ],
            max_tokens=1024,
            temperature=0.3,
            top_p=0.8
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logging.error(f"Error optimizing prompt: {str(e)}")
        return f"Error optimizing prompt: {str(e)}"

@app.route('/templates', methods=['GET'])
def get_templates():
    """Get available prompt templates"""
    return jsonify(PROMPT_TEMPLATES)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
