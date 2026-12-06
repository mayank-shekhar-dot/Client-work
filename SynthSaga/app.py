import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
import requests
import json
from datetime import datetime
import random

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"

def get_together_response(prompt, system_prompt="You are a creative AI assistant specialized in worldbuilding and storytelling."):
    """Send request to Together AI API"""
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
            "max_tokens": 2048,
            "temperature": 0.8,
            "top_p": 0.9
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API error: {e}")
        return f"⚠️ API Connection Error: Unable to connect to Together AI service. Please check your internet connection and try again."
    except KeyError as e:
        logging.error(f"Together AI API response format error: {e}")
        return f"⚠️ API Response Error: Unexpected response format from Together AI service."
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"⚠️ System Error: An unexpected error occurred. Please try again later."


@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate():
    """Main generation endpoint for all SynthSaga features"""
    try:
        data = request.get_json()
        feature = data.get('feature', '')
        params = data.get('params', {})
        
        if feature == 'world':
            return generate_world(params)
        elif feature == 'character':
            return generate_character(params)
        elif feature == 'saga':
            return generate_saga(params)
        elif feature == 'inspiration':
            return generate_inspiration(params)
        elif feature == 'faction':
            return generate_faction(params)
        elif feature == 'myth':
            return generate_myth(params)
        elif feature == 'timeline':
            return generate_timeline(params)
        elif feature == 'visualizer':
            return generate_visualizer(params)
        else:
            return jsonify({'error': 'Invalid feature requested'}), 400
            
    except Exception as e:
        logging.error(f"Error in generate endpoint: {e}")
        return jsonify({'error': 'An error occurred while processing your request'}), 500

def generate_world(params):
    """Generate world content"""
    genre = params.get('genre', 'fantasy')
    seed = params.get('seed', 'mysterious')
    
    prompt = f"""Create a detailed fantasy world with the following parameters:
Genre: {genre}
Seed concept: {seed}

Please provide:
1. World name and overview
2. 3-4 major continents with unique characteristics
3. Dominant cultures and civilizations
4. Key environmental features (climate, geography, magical elements)
5. Major conflicts or tensions
6. Notable locations or landmarks

Make it rich, immersive, and suitable for storytelling."""
    
    system_prompt = "You are a master worldbuilder who creates rich, detailed fantasy worlds with deep lore and interesting conflicts."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'world'})

def generate_character(params):
    """Generate character content"""
    race = params.get('race', 'human')
    character_class = params.get('class', 'warrior')
    
    prompt = f"""Create a detailed character with the following specifications:
Race: {race}
Class: {character_class}

Please provide:
1. Character name and appearance
2. Detailed backstory (origins, family, significant events)
3. Personality traits and quirks
4. Motivations and goals
5. Fears and weaknesses
6. Special abilities or skills
7. Important relationships
8. A defining moment in their past

Make the character complex, relatable, and suitable for epic adventures."""
    
    system_prompt = "You are a skilled character creator who develops complex, three-dimensional characters with rich backstories."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'character'})

def generate_saga(params):
    """Generate saga content"""
    title = params.get('title', 'The Lost Kingdom')
    theme = params.get('theme', 'heroic journey')
    chapter = params.get('chapter', 1)
    
    if chapter == 1:
        prompt = f"""Begin an epic saga with the following parameters:
Title: {title}
Theme: {theme}

Create Chapter 1 that includes:
1. Setting the scene and world
2. Introduction of main character(s)
3. The inciting incident that starts the adventure
4. Rich descriptions of the environment
5. Engaging dialogue
6. A compelling hook that leads to the next chapter

Write in an engaging, narrative style suitable for fantasy literature."""
    else:
        prompt = f"""Continue the saga '{title}' with Chapter {chapter}:
Theme: {theme}

Build upon the previous chapters to create:
1. Character development and progression
2. Advancing the main plot
3. New challenges or revelations
4. Rich world-building details
5. Compelling dialogue and action
6. A chapter-ending hook

Maintain consistency with the established world and characters while advancing the story."""
    
    system_prompt = "You are a master storyteller who creates epic fantasy sagas with rich narratives, compelling characters, and immersive worlds."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'saga', 'chapter': chapter})

def generate_inspiration(params):
    """Generate inspiration card content"""
    card_types = ['artifact', 'prophecy', 'mystery', 'region']
    card_type = params.get('type', random.choice(card_types))
    
    prompts = {
        'artifact': f"Create a mysterious and powerful artifact card including: name, appearance, magical properties, history, current location, and the legend surrounding it.",
        'prophecy': f"Create an ancient prophecy card including: the prophecy text, its origin, interpretations, key figures mentioned, and signs of its fulfillment.",
        'mystery': f"Create an unsolved mystery card including: the mystery description, clues discovered, theories, stakes involved, and potential consequences.",
        'region': f"Create a detailed region card including: region name, geography, inhabitants, culture, notable features, dangers, and adventure opportunities."
    }
    
    prompt = f"""Generate an inspiration card of type '{card_type}':

{prompts[card_type]}

Make it intriguing, detailed, and perfect for sparking creative storytelling sessions."""
    
    system_prompt = "You are a creative lore master who generates inspiring content for worldbuilders and storytellers."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'inspiration', 'card_type': card_type})

def generate_faction(params):
    """Generate faction content"""
    region_type = params.get('region_type', 'kingdom')
    
    prompt = f"""Create a detailed faction/kingdom for a {region_type} region:

Please provide:
1. Faction name and symbol/heraldry
2. Political structure and government type
3. Current leader(s) with detailed descriptions
4. Key nobles, advisors, or officials
5. Primary goals and ambitions
6. Resources and military strength
7. Alliances and enemies
8. Internal conflicts or challenges
9. Cultural characteristics
10. Territory and major cities

Make it politically complex and suitable for intrigue and conflict."""
    
    system_prompt = "You are a political strategist and worldbuilder who creates complex factions with realistic politics and compelling conflicts."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'faction'})

def generate_myth(params):
    """Generate myth content"""
    culture = params.get('culture', 'ancient')
    myth_type = params.get('myth_type', 'creation')
    
    prompt = f"""Create a {myth_type} myth for a {culture} culture:

Please provide:
1. The complete myth or legend
2. Cultural context and significance
3. Key figures (gods, heroes, spirits)
4. Moral or lesson conveyed
5. Ritual or ceremony associated with it
6. How it influences the culture today
7. Variations or interpretations
8. Sacred locations or objects related to it

Write in a style befitting ancient oral traditions, rich with symbolism and meaning."""
    
    system_prompt = "You are a mythologist and cultural anthropologist who creates authentic-feeling myths and legends with deep cultural significance."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'myth'})

def generate_timeline(params):
    """Generate timeline content"""
    world_name = params.get('world_name', 'The Realm')
    time_span = params.get('time_span', '1000 years')
    
    prompt = f"""Create a chronological timeline for the world '{world_name}' spanning {time_span}:

Please provide:
1. Major historical eras with descriptive names
2. Key events in chronological order
3. Important figures and their contributions
4. Wars, conflicts, and their outcomes
5. Cultural and technological developments
6. Natural disasters or magical events
7. Rise and fall of civilizations
8. Significant discoveries or inventions

Format as a detailed timeline with dates/ages and rich descriptions of each major event."""
    
    system_prompt = "You are a historian and chronicler who creates detailed, interconnected timelines that form the backbone of rich fictional worlds."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'timeline'})

def generate_visualizer(params):
    """Generate story visualization content"""
    story_input = params.get('story', '')
    
    prompt = f"""Analyze and visualize the following story or description:

"{story_input}"

Please provide:
1. Scene breakdown and key visual elements
2. Character descriptions and positioning
3. Environmental details (lighting, atmosphere, weather)
4. Important objects or symbols present
5. Mood and emotional tone
6. Color palette suggestions
7. Composition and focal points
8. Movement and action elements

Create a rich, detailed visualization that captures the essence of the scene."""
    
    system_prompt = "You are a master scene visualizer who can transform written descriptions into detailed visual breakdowns perfect for artists and creators."
    
    result = get_together_response(prompt, system_prompt)
    return jsonify({'content': result, 'type': 'visualizer'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
