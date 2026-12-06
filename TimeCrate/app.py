import os
import logging
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "timecrate_secret_key_2024")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai/suggest-tasks', methods=['POST'])
def suggest_tasks():
    """AI endpoint for task suggestions"""
    try:
        data = request.json
        current_time = data.get('current_time', datetime.now().strftime("%H:%M"))
        current_tasks = data.get('current_tasks', [])
        user_context = data.get('user_context', "")
        
        prompt = f"""You are a smart productivity assistant. The current time is {current_time}.
        
Current tasks: {json.dumps(current_tasks)}
User context: {user_context}

Please suggest 3-5 productive tasks for today, prioritized by urgency and importance. Format your response as a JSON array of objects with the following structure:
[
    {{
        "task": "task description",
        "priority": "high|medium|low",
        "category": "focus|errands|personal|work",
        "estimated_time": "time in minutes",
        "urgency": "urgent|important|routine"
    }}
]

Focus on realistic, actionable tasks that can be completed today."""

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": "You are a helpful productivity assistant that provides realistic task suggestions in JSON format."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 512,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            ai_response = response.json()
            content = ai_response['choices'][0]['message']['content']
            
            # Try to extract JSON from the response
            try:
                # Find JSON array in the response
                start_idx = content.find('[')
                end_idx = content.rfind(']') + 1
                if start_idx != -1 and end_idx != -1:
                    json_str = content[start_idx:end_idx]
                    suggested_tasks = json.loads(json_str)
                else:
                    # Fallback to manual parsing
                    suggested_tasks = [
                        {"task": "Review and prioritize email inbox", "priority": "high", "category": "work", "estimated_time": "30", "urgency": "important"},
                        {"task": "Take a 15-minute walk outside", "priority": "medium", "category": "personal", "estimated_time": "15", "urgency": "routine"},
                        {"task": "Plan tomorrow's priorities", "priority": "medium", "category": "focus", "estimated_time": "20", "urgency": "important"}
                    ]
            except json.JSONDecodeError:
                # Fallback suggestions if JSON parsing fails
                suggested_tasks = [
                    {"task": "Complete most important work task", "priority": "high", "category": "focus", "estimated_time": "60", "urgency": "urgent"},
                    {"task": "Organize workspace", "priority": "medium", "category": "errands", "estimated_time": "20", "urgency": "routine"},
                    {"task": "Review daily goals", "priority": "medium", "category": "personal", "estimated_time": "15", "urgency": "important"}
                ]
            
            return jsonify({"success": True, "tasks": suggested_tasks})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            # Return fallback suggestions
            fallback_tasks = [
                {"task": "Focus on your most important task", "priority": "high", "category": "focus", "estimated_time": "45", "urgency": "urgent"},
                {"task": "Take a short break and stretch", "priority": "low", "category": "personal", "estimated_time": "10", "urgency": "routine"},
                {"task": "Review and organize task list", "priority": "medium", "category": "work", "estimated_time": "20", "urgency": "important"}
            ]
            return jsonify({"success": True, "tasks": fallback_tasks})
            
    except Exception as e:
        logging.error(f"Error in suggest_tasks: {str(e)}")
        return jsonify({"success": False, "error": "Failed to generate task suggestions"}), 500

@app.route('/api/ai/reflect', methods=['POST'])
def ai_reflect():
    """AI endpoint for end-of-day reflection"""
    try:
        data = request.json
        completed_tasks = data.get('completed_tasks', [])
        time_spent = data.get('time_spent', {})
        user_notes = data.get('user_notes', "")
        
        prompt = f"""You are a thoughtful productivity coach. Based on today's accomplishments, provide a brief, encouraging reflection.

Completed tasks: {json.dumps(completed_tasks)}
Time spent on activities: {json.dumps(time_spent)}
User notes: {user_notes}

Provide a short, personalized reflection (2-3 sentences) that:
1. Acknowledges what was accomplished
2. Offers encouragement or insight
3. Suggests one small improvement for tomorrow

Keep it positive and motivational."""

        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "meta-llama/Llama-2-7b-chat-hf",
            "messages": [
                {"role": "system", "content": "You are an encouraging productivity coach who provides brief, personalized reflections."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200,
            "temperature": 0.8
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            ai_response = response.json()
            reflection = ai_response['choices'][0]['message']['content'].strip()
            return jsonify({"success": True, "reflection": reflection})
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            # Fallback reflection
            fallback_reflection = "You've made progress today! Every step forward counts, and consistency is key to building great habits. Tomorrow, focus on one priority task to start your day with momentum."
            return jsonify({"success": True, "reflection": fallback_reflection})
            
    except Exception as e:
        logging.error(f"Error in ai_reflect: {str(e)}")
        return jsonify({"success": False, "error": "Failed to generate reflection"}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

if __name__ == '__main__':
    logging.info("Starting TimeCrate Flask backend...")
    app.run(host='0.0.0.0', port=5000, debug=True)
