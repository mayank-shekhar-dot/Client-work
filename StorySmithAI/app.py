import os
import logging
from flask import Flask, request, jsonify, send_from_directory
import together

# Set up logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Initialize Together AI client
together.api_key = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate():
    """Handle AI generation requests for all story tools."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        tool = data.get('tool')
        user_input = data.get('input', '').strip()
        
        if not tool:
            return jsonify({'error': 'Tool type is required'}), 400
        
        if not user_input and tool != 'title_generator':
            return jsonify({'error': 'Input text is required'}), 400
        
        # Generate dynamic prompts based on the selected tool
        prompt = generate_prompt(tool, user_input, data.get('options', {}))
        
        if not prompt:
            return jsonify({'error': 'Invalid tool type'}), 400
        
        # Call Together AI API
        response = together.Complete.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            prompt=prompt,
            max_tokens=1000,
            temperature=0.7,
            top_p=0.9,
            stop=["<|endoftext|>", "\n\n---"]
        )
        
        if response and response.get('choices'):
            generated_text = response['choices'][0]['text'].strip()
            return jsonify({
                'success': True,
                'result': generated_text,
                'tool': tool
            })
        else:
            return jsonify({'error': 'No response from AI model'}), 500
            
    except Exception as e:
        logging.error(f"Generation error: {str(e)}")
        return jsonify({'error': f'Generation failed: {str(e)}'}), 500

def generate_prompt(tool, user_input, options):
    """Generate dynamic prompts based on the selected tool."""
    
    prompts = {
        'story_generator': f"""Write a complete, engaging story based on this prompt: "{user_input}"

Create a story with:
- Clear beginning, middle, and end
- Compelling characters
- Vivid descriptions
- Engaging dialogue
- Proper narrative structure

Story:""",

        'story_expander': f"""Continue this story in a natural, engaging way: "{user_input}"

Please:
- Maintain the same tone and style
- Keep character consistency
- Advance the plot meaningfully
- Add interesting details and dialogue
- Create a smooth transition

Continuation:""",

        'character_creator': f"""Create a detailed fictional character based on this description: "{user_input}"

Include:
- Name and age
- Physical appearance
- Personality traits
- Background/history
- Motivations and goals
- Unique quirks or characteristics
- Relationships with others

Character Profile:""",

        'title_generator': f"""Generate 10 creative, compelling titles for a story about: "{user_input}"

Make them:
- Intriguing and memorable
- Appropriate for the genre/theme
- Varied in style and approach
- Engaging to potential readers

Titles:""",

        'style_rewriter': f"""Rewrite the following text in a {options.get('tone', 'dramatic')} tone: "{user_input}"

Maintain the core meaning while adapting the style to be more {options.get('tone', 'dramatic')}. Focus on:
- Appropriate word choice
- Sentence structure
- Emotional tone
- Literary devices

Rewritten text:""",

        'story_summary': f"""Create a concise, engaging summary of this story: "{user_input}"

The summary should:
- Capture the main plot points
- Highlight key characters
- Maintain the story's tone
- Be compelling to potential readers
- Be approximately 2-3 sentences

Summary:"""
    }
    
    return prompts.get(tool)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
