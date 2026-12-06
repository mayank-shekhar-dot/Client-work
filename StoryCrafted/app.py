import os
import logging
import json
import requests
from flask import Flask, request, jsonify, send_from_directory
from io import BytesIO
import tempfile

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "storycrafted-secret-key")

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def call_together_ai(prompt, system_prompt="You are a creative writing assistant.", max_tokens=2000):
    """Call Together AI API with the given prompt"""
    try:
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
            "temperature": 0.7,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1.1
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return f"Error generating content: {str(e)}"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate_story', methods=['POST'])
def generate_story():
    """Generate a complete story with title, characters, and chapters"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        
        if not prompt:
            return jsonify({'error': 'No prompt provided'}), 400
        
        system_prompt = """You are a master storyteller. Create a complete story with the following structure:
        
        TITLE: [Creative title]
        GENRE: [Genre classification]
        THEME: [Main themes]
        
        CHARACTERS:
        - [Character 1]: [Brief description]
        - [Character 2]: [Brief description]
        (Add more as needed)
        
        STORY:
        Chapter 1: [Chapter title]
        [Chapter content]
        
        Chapter 2: [Chapter title]
        [Chapter content]
        
        (Continue with more chapters as appropriate)
        
        Make the story engaging, well-structured, and complete."""
        
        story = call_together_ai(prompt, system_prompt, max_tokens=3000)
        
        return jsonify({'story': story})
    except Exception as e:
        logging.error(f"Story generation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/build_plot', methods=['POST'])
def build_plot():
    """Interactive plot builder"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        section = data.get('section', 'introduction')
        
        system_prompts = {
            'introduction': "Create a compelling story introduction that sets the scene, introduces key characters, and establishes the tone.",
            'conflict': "Develop the main conflict or problem that drives the story forward. Create tension and obstacles.",
            'climax': "Build to the most intense moment of the story where the main conflict reaches its peak.",
            'resolution': "Provide a satisfying conclusion that resolves the conflict and ties up loose ends."
        }
        
        system_prompt = system_prompts.get(section, system_prompts['introduction'])
        full_prompt = f"Based on this story idea: {prompt}\n\nCreate the {section} section:"
        
        plot_section = call_together_ai(full_prompt, system_prompt, max_tokens=1500)
        
        return jsonify({'plot_section': plot_section, 'section': section})
    except Exception as e:
        logging.error(f"Plot building error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/create_character', methods=['POST'])
def create_character():
    """Character creator with detailed profiles"""
    try:
        data = request.get_json()
        character_brief = data.get('character_brief', '')
        story_context = data.get('story_context', '')
        
        system_prompt = """Create a detailed character profile with the following structure:
        
        NAME: [Character name]
        AGE: [Age]
        ROLE: [Role in story]
        
        PHYSICAL DESCRIPTION:
        [Detailed physical appearance]
        
        PERSONALITY:
        [Personality traits, quirks, mannerisms]
        
        BACKSTORY:
        [Character's history and background]
        
        MOTIVATION:
        [What drives this character]
        
        STRENGTHS:
        [Character's abilities and positive traits]
        
        FLAWS:
        [Character's weaknesses and negative traits]
        
        RELATIONSHIPS:
        [How they relate to other characters]
        
        CHARACTER ARC:
        [How they might change throughout the story]"""
        
        full_prompt = f"Story context: {story_context}\nCharacter brief: {character_brief}\n\nCreate a detailed character profile:"
        
        character = call_together_ai(full_prompt, system_prompt, max_tokens=2000)
        
        return jsonify({'character': character})
    except Exception as e:
        logging.error(f"Character creation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/build_world', methods=['POST'])
def build_world():
    """World builder for immersive settings"""
    try:
        data = request.get_json()
        world_brief = data.get('world_brief', '')
        genre = data.get('genre', 'fantasy')
        
        system_prompt = f"""Create a detailed world description for a {genre} story with the following structure:
        
        WORLD NAME: [Name of the world/setting]
        
        GEOGRAPHY:
        [Physical landscape, climate, important locations]
        
        TECHNOLOGY LEVEL:
        [Level of technological advancement]
        
        CULTURE & SOCIETY:
        [Social structure, customs, beliefs, languages]
        
        POLITICS & GOVERNMENT:
        [Political systems, rulers, conflicts]
        
        ECONOMY:
        [How the world's economy functions]
        
        MAGIC/SUPERNATURAL ELEMENTS:
        [Rules for magic, supernatural forces, special abilities]
        
        HISTORY:
        [Important historical events that shaped this world]
        
        CONFLICTS:
        [Current tensions, wars, or problems]
        
        UNIQUE FEATURES:
        [What makes this world special and memorable]"""
        
        full_prompt = f"World concept: {world_brief}\n\nCreate a detailed world:"
        
        world = call_together_ai(full_prompt, system_prompt, max_tokens=2500)
        
        return jsonify({'world': world})
    except Exception as e:
        logging.error(f"World building error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/enhance_story', methods=['POST'])
def enhance_story():
    """AI-powered story enhancer"""
    try:
        data = request.get_json()
        original_prompt = data.get('original_prompt', '')
        
        system_prompt = """You are a story enhancement expert. Take the user's basic prompt and enhance it by:
        1. Adding vivid descriptions
        2. Improving dialogue
        3. Enhancing pacing
        4. Adding conflict and tension
        5. Developing characters more deeply
        6. Creating more immersive world-building
        
        Provide both the enhanced version and explain the improvements made."""
        
        full_prompt = f"Original prompt: {original_prompt}\n\nEnhance this story prompt and explain the improvements:"
        
        enhancement = call_together_ai(full_prompt, system_prompt, max_tokens=2000)
        
        return jsonify({'enhancement': enhancement})
    except Exception as e:
        logging.error(f"Story enhancement error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/continue_story', methods=['POST'])
def continue_story():
    """Auto-continue story functionality"""
    try:
        data = request.get_json()
        existing_story = data.get('existing_story', '')
        tone = data.get('tone', 'consistent')
        
        system_prompt = f"""Continue this story in a {tone} tone. Maintain consistency with the existing plot, characters, and style. Add new developments that advance the story naturally."""
        
        full_prompt = f"Existing story:\n{existing_story}\n\nContinue the story:"
        
        continuation = call_together_ai(full_prompt, system_prompt, max_tokens=2000)
        
        return jsonify({'continuation': continuation})
    except Exception as e:
        logging.error(f"Story continuation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/convert_to_script', methods=['POST'])
def convert_to_script():
    """Convert story to screenplay format"""
    try:
        data = request.get_json()
        story_text = data.get('story_text', '')
        
        system_prompt = """Convert this story into proper screenplay format with:
        - Scene headings (INT./EXT. LOCATION - TIME)
        - Character names in caps
        - Action lines
        - Dialogue
        - Parentheticals for actor direction
        - Proper screenplay formatting
        
        Make it suitable for film/TV production."""
        
        full_prompt = f"Story to convert:\n{story_text}\n\nConvert to screenplay format:"
        
        script = call_together_ai(full_prompt, system_prompt, max_tokens=2500)
        
        return jsonify({'script': script})
    except Exception as e:
        logging.error(f"Script conversion error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/change_style', methods=['POST'])
def change_style():
    """Style switcher for different author styles"""
    try:
        data = request.get_json()
        story_text = data.get('story_text', '')
        style = data.get('style', 'J.K. Rowling')
        
        style_prompts = {
            'J.K. Rowling': "Rewrite in the style of J.K. Rowling with detailed descriptions, magical elements, and character-driven narrative.",
            'George R.R. Martin': "Rewrite in the style of George R.R. Martin with complex politics, morally grey characters, and intricate world-building.",
            'Edgar Allan Poe': "Rewrite in the style of Edgar Allan Poe with dark atmosphere, psychological tension, and Gothic elements.",
            'Manga style': "Rewrite in manga/anime style with dynamic action, expressive dialogue, and visual storytelling elements."
        }
        
        system_prompt = style_prompts.get(style, style_prompts['J.K. Rowling'])
        full_prompt = f"Original story:\n{story_text}\n\nRewrite in the specified style:"
        
        styled_story = call_together_ai(full_prompt, system_prompt, max_tokens=2000)
        
        return jsonify({'styled_story': styled_story, 'style': style})
    except Exception as e:
        logging.error(f"Style change error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/generate_template', methods=['POST'])
def generate_template():
    """Generate story from templates"""
    try:
        data = request.get_json()
        template_type = data.get('template_type', 'hero_journey')
        user_input = data.get('user_input', '')
        
        templates = {
            'hero_journey': """Create a Hero's Journey story with these elements:
            1. Ordinary World - Hero's normal life
            2. Call to Adventure - The inciting incident
            3. Refusal of the Call - Hero's hesitation
            4. Meeting the Mentor - Wise guide appears
            5. Crossing the Threshold - Hero commits to adventure
            6. Tests, Allies, Enemies - Challenges in new world
            7. Ordeal - Major crisis/darkest moment
            8. Reward - Hero survives and gains something
            9. The Road Back - Hero begins journey home
            10. Resurrection - Final test and transformation
            11. Return with Elixir - Hero returns changed""",
            
            'sci_fi': """Create a sci-fi story with these elements:
            - Futuristic setting with advanced technology
            - Exploration of scientific concepts
            - Conflict between different worlds/species
            - Moral questions about technology and humanity
            - Space travel, alien encounters, or dystopian society""",
            
            'mystery': """Create a locked-room mystery with these elements:
            - A crime committed in an impossible situation
            - Limited suspects with alibis
            - Clues that seem contradictory
            - A detective character who solves the puzzle
            - Red herrings and misdirection
            - Logical solution that explains everything""",
            
            'slice_of_life': """Create a slice-of-life teenage drama with these elements:
            - Realistic teenage characters and situations
            - School or family setting
            - Coming-of-age themes
            - Relationship dynamics and social pressures
            - Emotional growth and self-discovery
            - Authentic dialogue and situations"""
        }
        
        template_prompt = templates.get(template_type, templates['hero_journey'])
        system_prompt = f"{template_prompt}\n\nUse this template structure to create an engaging story."
        
        full_prompt = f"User's story idea: {user_input}\n\nCreate a story using the template:"
        
        template_story = call_together_ai(full_prompt, system_prompt, max_tokens=2500)
        
        return jsonify({'template_story': template_story, 'template_type': template_type})
    except Exception as e:
        logging.error(f"Template generation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/download_story', methods=['POST'])
def download_story():
    """Download story as .txt file"""
    try:
        data = request.get_json()
        story_content = data.get('story_content', '')
        filename = data.get('filename', 'story.txt')
        
        # Create a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp_file:
            tmp_file.write(story_content)
            tmp_file_path = tmp_file.name
        
        return send_file(tmp_file_path, as_attachment=True, download_name=filename, mimetype='text/plain')
    except Exception as e:
        logging.error(f"Download error: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
