import os
import logging
import json
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "insightloop-dev-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "meta-llama/Llama-3-8b-chat-hf"

@app.route('/')
def index():
    """Serve the main HTML file"""
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_insight():
    """Generate insights using Together AI API"""
    try:
        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        user_prompt = data.get('prompt', '').strip()
        loop_depth = data.get('loop_depth', 1)
        
        if not user_prompt:
            return jsonify({"error": "Prompt cannot be empty"}), 400
        
        if not TOGETHER_API_KEY:
            return jsonify({"error": "Together AI API key not configured"}), 500
        
        # Validate loop depth
        try:
            loop_depth = max(1, min(int(loop_depth), 5))  # Limit between 1-5
        except (ValueError, TypeError):
            loop_depth = 1
        
        # Create enhanced prompt based on loop depth
        enhanced_prompt = create_enhanced_prompt(user_prompt, loop_depth)
        
        # Prepare API request
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {
                    "role": "system",
                    "content": "You are InsightLoop, an advanced AI assistant that generates deep, refined insights. Provide structured, actionable analysis with clear takeaways."
                },
                {
                    "role": "user",
                    "content": enhanced_prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        app.logger.debug(f"Sending request to Together AI with prompt length: {len(enhanced_prompt)}")
        
        # Make API request
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code != 200:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return jsonify({
                "error": f"AI service error: {response.status_code}"
            }), 500
        
        response_data = response.json()
        
        if 'choices' not in response_data or not response_data['choices']:
            app.logger.error(f"Invalid API response: {response_data}")
            return jsonify({"error": "Invalid response from AI service"}), 500
        
        insight = response_data['choices'][0]['message']['content'].strip()
        
        # Format the response
        formatted_insight = format_insight_response(insight, user_prompt, loop_depth)
        
        return jsonify({
            "insight": formatted_insight,
            "original_prompt": user_prompt,
            "loop_depth": loop_depth,
            "timestamp": int(requests.get('http://worldtimeapi.org/api/timezone/UTC').json()['unixtime']) if True else None
        })
        
    except requests.exceptions.Timeout:
        app.logger.error("Request timeout to Together AI API")
        return jsonify({"error": "Request timeout - please try again"}), 408
    
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Request error: {str(e)}")
        return jsonify({"error": "Failed to connect to AI service"}), 503
    
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500

def create_enhanced_prompt(user_prompt, loop_depth):
    """Create an enhanced prompt based on loop depth"""
    if loop_depth == 1:
        return f"""Analyze this topic and provide key insights:

{user_prompt}

Please provide:
1. Key facts and observations
2. Main insights and implications
3. Actionable takeaways"""
    
    elif loop_depth == 2:
        return f"""Perform a deeper analysis of this topic with multiple perspectives:

{user_prompt}

Please provide:
1. Fact extraction and context
2. Multiple viewpoint analysis
3. Deeper implications and connections
4. Refined insights and recommendations"""
    
    elif loop_depth == 3:
        return f"""Conduct a comprehensive multi-layered analysis:

{user_prompt}

Please provide:
1. Thorough fact extraction and background
2. Multi-perspective analysis (different angles)
3. Cause-and-effect relationships
4. Strategic implications
5. Refined actionable insights with priority levels"""
    
    elif loop_depth == 4:
        return f"""Perform an expert-level comprehensive analysis:

{user_prompt}

Please provide:
1. Complete context and fact extraction
2. Multi-dimensional perspective analysis
3. Systems thinking approach (interconnections)
4. Risk and opportunity assessment
5. Strategic recommendations with implementation steps
6. Refined high-value insights with success metrics"""
    
    else:  # loop_depth == 5
        return f"""Conduct a master-level exhaustive analysis:

{user_prompt}

Please provide:
1. Comprehensive fact extraction and historical context
2. Multi-stakeholder perspective analysis
3. Systems thinking with feedback loops
4. Scenario analysis (best/worst/likely cases)
5. Strategic roadmap with milestones
6. Risk mitigation strategies
7. Ultimate refined insights with measurement frameworks
8. Future implications and evolution pathways"""

def format_insight_response(insight, original_prompt, loop_depth):
    """Format the AI response for better presentation"""
    timestamp = "just now"  # Simple timestamp
    
    formatted = f"""
<div class="insight-header">
    <div class="insight-meta">
        <span class="loop-indicator">Loop Depth: {loop_depth}</span>
        <span class="timestamp">{timestamp}</span>
    </div>
</div>

<div class="insight-content">
{insight}
</div>

<div class="insight-footer">
    <small>Original query: "{original_prompt[:100]}{'...' if len(original_prompt) > 100 else ''}"</small>
</div>
"""
    
    return formatted.strip()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
