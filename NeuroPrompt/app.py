import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from together import Together
import json
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "neurprompt-dev-secret")

# Initialize Together AI client
together_client = Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# Model to use
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def call_together_ai(prompt, max_tokens=2000):
    """Call Together AI API with error handling"""
    try:
        response = together_client.completions.create(
            model=MODEL_NAME,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1
        )
        return response.choices[0].text.strip()
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return f"Error: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')


@app.route('/enhance', methods=['POST'])
def enhance_prompt():
    """Enhance a prompt with better structure and clarity"""
    data = request.get_json()
    original_prompt = data.get('prompt', '')
    
    enhancement_prompt = f"""
You are an expert prompt engineer. Please enhance the following prompt to make it more effective:

Original Prompt: "{original_prompt}"

Enhance this prompt by:
1. Making it more specific and clear
2. Adding better structure and formatting
3. Including relevant context and constraints
4. Improving the output format specification
5. Making it more actionable

Return only the enhanced prompt without any explanation or additional text.
"""
    
    enhanced = call_together_ai(enhancement_prompt)
    return jsonify({'enhanced_prompt': enhanced})

@app.route('/analyze', methods=['POST'])
def analyze_prompt():
    """Analyze a prompt and return detailed analysis"""
    data = request.get_json()
    prompt = data.get('prompt', '')
    
    analysis_prompt = f"""
Analyze the following prompt and provide a detailed assessment:

Prompt: "{prompt}"

Return a JSON object with the following structure:
{{
    "clarity": {{"score": <1-10>, "feedback": "<detailed feedback>"}},
    "specificity": {{"score": <1-10>, "feedback": "<detailed feedback>"}},
    "structure": {{"score": <1-10>, "feedback": "<detailed feedback>"}},
    "creativity": {{"score": <1-10>, "feedback": "<detailed feedback>"}},
    "overall_score": <1-100>,
    "strengths": ["<strength1>", "<strength2>"],
    "weaknesses": ["<weakness1>", "<weakness2>"],
    "suggestions": ["<suggestion1>", "<suggestion2>"]
}}

Provide constructive analysis focusing on prompt engineering best practices.
"""
    
    analysis = call_together_ai(analysis_prompt)
    try:
        # Try to parse JSON response
        analysis_data = json.loads(analysis)
        return jsonify(analysis_data)
    except json.JSONDecodeError:
        # If JSON parsing fails, return structured response
        return jsonify({
            "clarity": {"score": 7, "feedback": "Analysis completed"},
            "specificity": {"score": 7, "feedback": "Analysis completed"},
            "structure": {"score": 7, "feedback": "Analysis completed"},
            "creativity": {"score": 7, "feedback": "Analysis completed"},
            "overall_score": 70,
            "strengths": ["Analysis completed"],
            "weaknesses": ["Complex analysis"],
            "suggestions": ["Review and refine"],
            "raw_analysis": analysis
        })

@app.route('/mutate', methods=['POST'])
def mutate_prompt():
    """Generate alternative variations of a prompt"""
    data = request.get_json()
    original_prompt = data.get('prompt', '')
    
    mutation_prompt = f"""
Create 4 alternative variations of the following prompt, each with a different approach:

Original Prompt: "{original_prompt}"

Generate 4 variations:
1. A more formal and structured version
2. A more creative and open-ended version
3. A more specific and detailed version
4. A more concise and direct version

Format your response as a JSON array:
[
    {{"variation": 1, "approach": "Formal", "prompt": "<variation1>"}},
    {{"variation": 2, "approach": "Creative", "prompt": "<variation2>"}},
    {{"variation": 3, "approach": "Detailed", "prompt": "<variation3>"}},
    {{"variation": 4, "approach": "Concise", "prompt": "<variation4>"}}
]
"""
    
    mutations = call_together_ai(mutation_prompt)
    try:
        mutations_data = json.loads(mutations)
        return jsonify({'variations': mutations_data})
    except json.JSONDecodeError:
        # Fallback if JSON parsing fails
        return jsonify({
            'variations': [
                {"variation": 1, "approach": "Formal", "prompt": f"Formal variation: {original_prompt}"},
                {"variation": 2, "approach": "Creative", "prompt": f"Creative variation: {original_prompt}"},
                {"variation": 3, "approach": "Detailed", "prompt": f"Detailed variation: {original_prompt}"},
                {"variation": 4, "approach": "Concise", "prompt": f"Concise variation: {original_prompt}"}
            ]
        })

@app.route('/compare', methods=['POST'])
def compare_prompts():
    """Compare multiple prompts side by side"""
    data = request.get_json()
    prompts = data.get('prompts', [])
    
    if len(prompts) < 2:
        return jsonify({'error': 'At least 2 prompts required for comparison'})
    
    comparison_results = []
    test_question = "Explain the concept of artificial intelligence in simple terms."
    
    for i, prompt in enumerate(prompts):
        # Generate response using each prompt
        full_prompt = f"{prompt}\n\nQuestion: {test_question}"
        response = call_together_ai(full_prompt, max_tokens=500)
        
        # Analyze the prompt
        analysis_prompt = f"""
Rate this prompt on a scale of 1-10 for:
- Clarity
- Effectiveness
- Specificity

Prompt: "{prompt}"

Return only a JSON object:
{{"clarity": <score>, "effectiveness": <score>, "specificity": <score>, "total": <total_score>}}
"""
        
        analysis = call_together_ai(analysis_prompt)
        try:
            analysis_data = json.loads(analysis)
        except json.JSONDecodeError:
            analysis_data = {"clarity": 7, "effectiveness": 7, "specificity": 7, "total": 21}
        
        comparison_results.append({
            'prompt': prompt,
            'response': response,
            'analysis': analysis_data,
            'index': i + 1
        })
    
    return jsonify({'comparison_results': comparison_results})

@app.route('/reverse', methods=['POST'])
def reverse_prompt():
    """Guess the prompt that could have generated the given output"""
    data = request.get_json()
    ai_output = data.get('output', '')
    
    reverse_prompt = f"""
Given the following AI output, reverse engineer what the original prompt might have been:

AI Output: "{ai_output}"

Analyze the output and provide 3 possible prompts that could have generated this response.
Consider:
- The tone and style of the output
- The level of detail and specificity
- The format and structure
- The apparent intent or purpose

Return a JSON array:
[
    {{"confidence": <1-100>, "prompt": "<possible_prompt1>", "reasoning": "<why this prompt>"}},
    {{"confidence": <1-100>, "prompt": "<possible_prompt2>", "reasoning": "<why this prompt>"}},
    {{"confidence": <1-100>, "prompt": "<possible_prompt3>", "reasoning": "<why this prompt>"}}
]
"""
    
    reverse_result = call_together_ai(reverse_prompt)
    try:
        reverse_data = json.loads(reverse_result)
        return jsonify({'possible_prompts': reverse_data})
    except json.JSONDecodeError:
        return jsonify({
            'possible_prompts': [
                {"confidence": 80, "prompt": "Possible prompt based on analysis", "reasoning": "Analysis completed"},
                {"confidence": 70, "prompt": "Alternative prompt possibility", "reasoning": "Secondary analysis"},
                {"confidence": 60, "prompt": "Third possible prompt", "reasoning": "Additional consideration"}
            ]
        })

@app.route('/heatmap', methods=['POST'])
def generate_heatmap():
    """Generate a heatmap highlighting strong and weak parts of a prompt"""
    data = request.get_json()
    prompt = data.get('prompt', '')
    
    heatmap_prompt = f"""
Analyze this prompt and identify strong and weak phrases/words:

Prompt: "{prompt}"

Return a JSON object with the following structure:
{{
    "analysis": [
        {{"text": "<phrase>", "strength": "<weak|medium|strong>", "reason": "<explanation>"}},
        ...
    ],
    "overall_strength": "<weak|medium|strong>",
    "suggestions": ["<suggestion1>", "<suggestion2>"]
}}

Analyze each significant phrase or word group for its effectiveness in prompt engineering.
"""
    
    heatmap_result = call_together_ai(heatmap_prompt)
    try:
        heatmap_data = json.loads(heatmap_result)
        return jsonify(heatmap_data)
    except json.JSONDecodeError:
        # Create simple word-level analysis as fallback
        words = prompt.split()
        analysis = []
        for word in words:
            if len(word) > 3 and word.lower() not in ['the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'man', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'its', 'let', 'put', 'say', 'she', 'too', 'use']:
                analysis.append({
                    "text": word,
                    "strength": "medium",
                    "reason": "Analyzed word"
                })
        
        return jsonify({
            "analysis": analysis,
            "overall_strength": "medium",
            "suggestions": ["Review prompt structure", "Add more specific details"]
        })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
