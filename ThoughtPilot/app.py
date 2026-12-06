import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string,  send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "thoughtpilot-secret-key-2025")

# Together API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# In-memory storage for thoughts (in production, use a database)
thoughts_storage = []
templates_storage = {
    "swot": {
        "name": "SWOT Analysis",
        "description": "Analyze Strengths, Weaknesses, Opportunities, and Threats",
        "prompt": "Conduct a comprehensive SWOT analysis for: {topic}. Provide clear sections for Strengths, Weaknesses, Opportunities, and Threats with specific examples."
    },
    "decision": {
        "name": "Decision Matrix",
        "description": "Systematic decision-making framework",
        "prompt": "Create a decision matrix for: {topic}. List options, criteria, pros and cons, and provide a recommendation with reasoning."
    },
    "problem_solution": {
        "name": "Problem-Solution Analyzer",
        "description": "Break down problems and generate solutions",
        "prompt": "Analyze this problem: {topic}. Break it down into root causes, potential solutions, implementation steps, and expected outcomes."
    },
    "brainstorm": {
        "name": "Creative Brainstormer",
        "description": "Generate creative ideas and alternatives",
        "prompt": "Brainstorm creative ideas for: {topic}. Provide 10 unique approaches, explain the most promising ones, and suggest next steps."
    },
    "startup_validator": {
        "name": "Startup Idea Validator",
        "description": "Validate business ideas and concepts",
        "prompt": "Validate this startup idea: {topic}. Analyze market potential, competition, feasibility, risks, and provide actionable recommendations."
    }
}

def call_together_api(prompt, system_message="You are ThoughtPilot, an AI thinking assistant that helps users explore ideas, solve problems, and think more clearly."):
    """Call Together API for AI processing"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    
    except Exception as e:
        logging.error(f"Error calling Together API: {str(e)}")
        return f"I apologize, but I'm having trouble processing your request right now. Error: {str(e)}"

def save_thought(content, ai_response, template_used=None):
    """Save thought to storage"""
    thought = {
        "id": len(thoughts_storage) + 1,
        "content": content,
        "ai_response": ai_response,
        "template_used": template_used,
        "timestamp": datetime.now().isoformat(),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    thoughts_storage.append(thought)
    return thought

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/process', methods=['POST'])
def process_thought():
    """Process user input with AI"""
    try:
        data = request.json
        user_input = data.get('input', '').strip()
        template_key = data.get('template', 'general')
        
        if not user_input:
            return jsonify({"error": "Please provide some input to think about."}), 400
        
        # Prepare prompt based on template
        if template_key in templates_storage:
            template = templates_storage[template_key]
            prompt = template["prompt"].format(topic=user_input)
            system_message = f"You are ThoughtPilot, an AI thinking assistant. Use the {template['name']} framework to help the user think through their topic systematically."
        else:
            prompt = f"Help me think through this topic: {user_input}. Provide structured insights, ask clarifying questions, and suggest different perspectives to explore."
            system_message = "You are ThoughtPilot, an AI thinking assistant that helps users explore ideas, solve problems, and think more clearly."
        
        # Get AI response
        ai_response = call_together_api(prompt, system_message)
        
        # Save thought
        thought = save_thought(user_input, ai_response, template_key if template_key != 'general' else None)
        
        return jsonify({
            "success": True,
            "response": ai_response,
            "thought_id": thought["id"],
            "timestamp": thought["timestamp"]
        })
    
    except Exception as e:
        logging.error(f"Error processing thought: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """Get available thinking templates"""
    return jsonify(templates_storage)

@app.route('/api/thoughts', methods=['GET'])
def get_thoughts():
    """Get thought history"""
    # Return thoughts in reverse chronological order
    return jsonify(sorted(thoughts_storage, key=lambda x: x["timestamp"], reverse=True))

@app.route('/api/thoughts/<int:thought_id>', methods=['GET'])
def get_thought(thought_id):
    """Get specific thought by ID"""
    thought = next((t for t in thoughts_storage if t["id"] == thought_id), None)
    if not thought:
        return jsonify({"error": "Thought not found"}), 404
    return jsonify(thought)

@app.route('/api/expand', methods=['POST'])
def expand_thought():
    """Expand a thought with more details"""
    try:
        data = request.json
        original_thought = data.get('thought', '').strip()
        
        if not original_thought:
            return jsonify({"error": "Please provide a thought to expand."}), 400
        
        prompt = f"Expand and elaborate on this idea with more depth, examples, and actionable insights: {original_thought}"
        system_message = "You are ThoughtPilot. Take the user's brief idea and expand it into a comprehensive, detailed exploration with practical examples and next steps."
        
        expanded_response = call_together_api(prompt, system_message)
        
        # Save expanded thought
        thought = save_thought(f"[EXPANDED] {original_thought}", expanded_response, "expansion")
        
        return jsonify({
            "success": True,
            "expanded_response": expanded_response,
            "thought_id": thought["id"]
        })
    
    except Exception as e:
        logging.error(f"Error expanding thought: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/api/synthesize', methods=['POST'])
def synthesize_thoughts():
    """Synthesize multiple thoughts into a summary"""
    try:
        data = request.json
        thought_ids = data.get('thought_ids', [])
        
        if not thought_ids:
            return jsonify({"error": "Please provide thought IDs to synthesize."}), 400
        
        # Get thoughts by IDs
        selected_thoughts = [t for t in thoughts_storage if t["id"] in thought_ids]
        
        if not selected_thoughts:
            return jsonify({"error": "No valid thoughts found for synthesis."}), 400
        
        # Combine thoughts for synthesis
        combined_content = "\n\n".join([f"Thought {t['id']}: {t['content']}\nAI Response: {t['ai_response']}" for t in selected_thoughts])
        
        prompt = f"Synthesize these related thoughts into a coherent summary with key insights and actionable recommendations:\n\n{combined_content}"
        system_message = "You are ThoughtPilot. Analyze multiple thoughts and create a clear, comprehensive synthesis that identifies patterns, connections, and actionable next steps."
        
        synthesis_response = call_together_api(prompt, system_message)
        
        # Save synthesis
        thought = save_thought(f"[SYNTHESIS] Combined {len(selected_thoughts)} thoughts", synthesis_response, "synthesis")
        
        return jsonify({
            "success": True,
            "synthesis": synthesis_response,
            "thought_id": thought["id"],
            "synthesized_count": len(selected_thoughts)
        })
    
    except Exception as e:
        logging.error(f"Error synthesizing thoughts: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
