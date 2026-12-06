import os
import logging
import random
from io import BytesIO
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "magical-garden-secret-key")

# Story templates and components for magical garden adventures
STORY_TEMPLATES = [
    "In the mystical realm of {setting}, {character_name} discovered a hidden garden where {magical_element} grew wild. Their quest to {goal} led them through enchanted pathways lined with {plant_type} that {plant_behavior}. As they ventured deeper, they encountered {creature} who {creature_action}. With determination and a touch of magic, {character_name} {achievement} and learned that {lesson}.",
    
    "Deep within {setting}, {character_name} inherited an ancient garden from their grandmother. The garden was special because {magical_element} possessed the power to {magic_power}. To achieve their dream of {goal}, they needed to cultivate {plant_type} that {plant_behavior}. Along the way, {creature} {creature_action} and taught {character_name} that {lesson}. Through patience and wonder, they {achievement}.",
    
    "Once upon a time in {setting}, {character_name} stumbled upon a forgotten garden where time moved differently. Here, {magical_element} could {magic_power}, and {plant_type} {plant_behavior} according to the gardener's heart. Seeking to {goal}, {character_name} befriended {creature} who {creature_action}. Together, they discovered that {achievement} was possible when {lesson}.",
    
    "In the heart of {setting}, {character_name} found themselves chosen as the new guardian of a magical garden. The garden's {magical_element} had the ability to {magic_power}, but only for those pure of heart. To fulfill their destiny of {goal}, they learned to tend {plant_type} that {plant_behavior}. When {creature} {creature_action}, {character_name} realized {lesson} and successfully {achievement}."
]

MAGICAL_ELEMENTS = [
    "crystalline flowers", "singing mushrooms", "starlight petals", "moonbeam seeds", "rainbow moss",
    "whispering vines", "glowing herbs", "enchanted soil", "fairy dust spores", "dragon's breath blooms",
    "time-twisted roots", "ethereal butterflies", "phoenix feathers", "unicorn tears", "mermaid scales"
]

PLANT_TYPES = [
    "luminescent roses", "melody-making marigolds", "dancing daisies", "giggling sunflowers", "sleepy lavender",
    "bouncing berries", "tickling tulips", "wise old oaks", "chattering cherry trees", "dreaming daffodils",
    "magical mint", "thoughtful thyme", "brave basil", "curious carnations", "jolly jasmine"
]

PLANT_BEHAVIORS = [
    "bloomed only under starlight", "sang lullabies to tired visitors", "changed colors with emotions",
    "granted wishes to kind hearts", "danced in the morning breeze", "whispered ancient secrets",
    "glowed brighter with each act of kindness", "grew taller with laughter", "sprouted rainbow petals",
    "hummed magical melodies", "shimmered with inner light", "swayed to unheard music"
]

CREATURES = [
    "a wise garden gnome", "a playful fairy", "a gentle dragon", "a talking rabbit", "a magical butterfly",
    "an ancient tree spirit", "a friendly phoenix", "a curious unicorn", "a helpful pixie", "a kind mushroom",
    "a wise owl", "a giggling sprite", "a gentle giant", "a magical cat", "a singing bird"
]

CREATURE_ACTIONS = [
    "offered guidance and friendship", "shared ancient gardening wisdom", "taught the language of plants",
    "revealed hidden garden secrets", "showed the way to rare seeds", "granted a magical blessing",
    "protected the garden from harm", "shared stories of old gardeners", "taught the art of plant magic",
    "became a loyal companion", "revealed the garden's true purpose", "shared the secret of growth"
]

MAGIC_POWERS = [
    "heal broken hearts", "bring dreams to life", "make time stand still", "grant courage to the timid",
    "spread joy throughout the land", "create bridges between worlds", "turn sorrow into hope",
    "make plants grow instantly", "communicate with all living things", "bring peace to troubled souls",
    "unlock hidden potential", "reveal inner beauty", "grant wisdom beyond years"
]

ACHIEVEMENTS = [
    "created the most beautiful garden ever seen", "brought magic back to their village",
    "learned the true meaning of growth", "discovered their own inner magic", "saved the enchanted realm",
    "united all garden creatures in harmony", "became the greatest gardener of their time",
    "unlocked the garden's ancient mysteries", "brought life to barren lands", "found their true calling",
    "healed the wounded earth", "created a sanctuary for all magical beings"
]

LESSONS = [
    "patience and care make everything beautiful", "true magic comes from a loving heart",
    "every living thing deserves respect and kindness", "growth takes time but is always worth it",
    "the greatest treasures are found in nature", "friendship makes any garden bloom brighter",
    "courage can be found in the smallest seeds", "wonder exists in every corner of the world",
    "nurturing others helps us grow too", "magic is real for those who believe",
    "every ending is a new beginning", "love makes everything possible"
]

SETTINGS = [
    "the Enchanted Valley of Everbloom", "the Mystical Gardens of Moonshire", "the Secret Grove of Starfall",
    "the Magical Meadows of Whisperwind", "the Hidden Sanctuary of Dreamdale", "the Eternal Gardens of Wonderheart",
    "the Celestial Conservatory of Lightwell", "the Fairy Ring Forest of Gigglewood", "the Dragon's Garden of Flameheart",
    "the Crystal Cavern Greenhouse", "the Floating Gardens of Cloudcastle", "the Underwater Gardens of Pearlbay"
]

def generate_story(character_name, genre, setting, goal):
    """Generate a magical garden story based on user inputs"""
    try:
        # Select random components
        template = random.choice(STORY_TEMPLATES)
        magical_element = random.choice(MAGICAL_ELEMENTS)
        plant_type = random.choice(PLANT_TYPES)
        plant_behavior = random.choice(PLANT_BEHAVIORS)
        creature = random.choice(CREATURES)
        creature_action = random.choice(CREATURE_ACTIONS)
        magic_power = random.choice(MAGIC_POWERS)
        achievement = random.choice(ACHIEVEMENTS)
        lesson = random.choice(LESSONS)
        
        # Use provided setting or generate one
        story_setting = setting if setting.strip() else random.choice(SETTINGS)
        
        # Format the story
        story = template.format(
            character_name=character_name,
            setting=story_setting,
            goal=goal,
            magical_element=magical_element,
            plant_type=plant_type,
            plant_behavior=plant_behavior,
            creature=creature,
            creature_action=creature_action,
            magic_power=magic_power,
            achievement=achievement,
            lesson=lesson
        )
        
        return story
    except Exception as e:
        logging.error(f"Error generating story: {e}")
        return "Once upon a time, there was a magical error in the garden. Please try planting your story again!"

def create_pdf(title, story, character_name):
    """Create a PDF document from the story"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor='darkgreen'
    )
    
    story_style = ParagraphStyle(
        'CustomStory',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=12,
        alignment=TA_JUSTIFY,
        leftIndent=20,
        rightIndent=20
    )
    
    # Build PDF content
    content = []
    content.append(Paragraph(f"The Magical Garden Adventures of {character_name}", title_style))
    content.append(Spacer(1, 20))
    content.append(Paragraph(story, story_style))
    
    doc.build(content)
    buffer.seek(0)
    return buffer

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate_story', methods=['POST'])
def generate_story_endpoint():
    """API endpoint to generate a story"""
    try:
        data = request.get_json()
        
        # Validate input
        character_name = data.get('character_name', '').strip()
        genre = data.get('genre', '').strip()
        setting = data.get('setting', '').strip()
        goal = data.get('goal', '').strip()
        
        if not character_name:
            return jsonify({'error': 'Character name is required'}), 400
        
        if not goal:
            return jsonify({'error': 'Character goal is required'}), 400
        
        # Generate story
        story = generate_story(character_name, genre, setting, goal)
        
        return jsonify({
            'story': story,
            'character_name': character_name,
            'setting': setting if setting else 'a magical realm',
            'goal': goal
        })
        
    except Exception as e:
        logging.error(f"Error in generate_story_endpoint: {e}")
        return jsonify({'error': 'An error occurred while generating your story. Please try again.'}), 500

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    """Generate and download story as PDF"""
    try:
        data = request.get_json()
        
        character_name = data.get('character_name', 'Hero')
        story = data.get('story', '')
        
        if not story:
            return jsonify({'error': 'No story to download'}), 400
        
        # Create PDF
        pdf_buffer = create_pdf("Magical Garden Adventure", story, character_name)
        
        filename = f"magical_garden_story_{character_name.replace(' ', '_').lower()}.pdf"
        
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )
        
    except Exception as e:
        logging.error(f"Error in download_pdf: {e}")
        return jsonify({'error': 'Failed to generate PDF. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
