import os
import requests
import random
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "AIzaSyAC9pIk15FtKK-ajkue6NfZhyxMyNt6R34")
CORS(app)

# Dictionary API configurations
ENGLISH_API_BASE = "https://api.dictionaryapi.dev/api/v2/entries/en/"
HINDI_API_BASE = "https://api.dictionaryapi.dev/api/v2/entries/hi/"

# Fallback word lists for offline functionality
ENGLISH_WORDS = [
    "serendipity", "eloquent", "ephemeral", "ubiquitous", "perspicacious",
    "magnanimous", "resilient", "ameliorate", "benevolent", "cogent",
    "diligent", "facetious", "gregarious", "ineffable", "juxtapose",
    "kinetic", "lethargic", "meticulous", "nefarious", "ostentatious",
    "pragmatic", "quintessential", "reticent", "sagacious", "tenacious",
    "verbose", "whimsical", "xenophobia", "zealous", "alacrity"
]

HINDI_WORDS = [
    "आनंद", "शांति", "प्रेम", "दया", "करुणा",
    "विनम्रता", "धैर्य", "साहस", "बुद्धि", "ज्ञान",
    "सत्य", "न्याय", "अहिंसा", "सेवा", "त्याग",
    "संयम", "विवेक", "उत्साह", "आशा", "विश्वास",
    "सम्मान", "गर्व", "खुशी", "सफलता", "उन्नति",
    "प्रगति", "विकास", "समृद्धि", "कल्याण", "मंगल"
]

def get_word_definition(word, language="en"):
    """Fetch word definition from dictionary API"""
    try:
        if language == "hi":
            # For Hindi words, use a different approach or API
            # For now, we'll return a basic structure
            return create_hindi_word_data(word)
        else:
            url = f"{ENGLISH_API_BASE}{word}"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                return format_word_data(data[0], language)
            else:
                return create_fallback_word_data(word, language)
                
    except Exception as e:
        logger.error(f"Error fetching word definition: {e}")
        return create_fallback_word_data(word, language)

def format_word_data(api_data, language):
    """Format API response into standard structure"""
    word = api_data.get('word', '')
    phonetics = api_data.get('phonetics', [])
    meanings = api_data.get('meanings', [])
    
    # Extract pronunciation
    pronunciation = ""
    audio_url = ""
    for phonetic in phonetics:
        if phonetic.get('text'):
            pronunciation = phonetic.get('text', '')
        if phonetic.get('audio'):
            audio_url = phonetic.get('audio', '')
            break
    
    # Extract meanings, synonyms, antonyms
    definitions = []
    synonyms = set()
    antonyms = set()
    parts_of_speech = set()
    
    for meaning in meanings:
        part_of_speech = meaning.get('partOfSpeech', '')
        if part_of_speech:
            parts_of_speech.add(part_of_speech)
        
        for definition in meaning.get('definitions', []):
            definitions.append({
                'definition': definition.get('definition', ''),
                'example': definition.get('example', ''),
                'partOfSpeech': part_of_speech
            })
            
            # Collect synonyms and antonyms
            for syn in definition.get('synonyms', []):
                synonyms.add(syn)
            for ant in definition.get('antonyms', []):
                antonyms.add(ant)
    
    return {
        'word': word,
        'pronunciation': pronunciation,
        'audio': audio_url,
        'partOfSpeech': list(parts_of_speech),
        'definitions': definitions,
        'synonyms': list(synonyms)[:5],  # Limit to 5
        'antonyms': list(antonyms)[:5],   # Limit to 5
        'language': language,
        'origin': f"Etymology information for {word}",
        'funFact': f"Interesting fact about the word '{word}'"
    }

def create_fallback_word_data(word, language):
    """Create fallback data when API fails"""
    return {
        'word': word,
        'pronunciation': f"/{word}/",
        'audio': "",
        'partOfSpeech': ['noun'],
        'definitions': [{
            'definition': f"Definition for {word} (offline mode)",
            'example': f"Example sentence using {word}.",
            'partOfSpeech': 'noun'
        }],
        'synonyms': [],
        'antonyms': [],
        'language': language,
        'origin': f"Origin information for {word}",
        'funFact': f"This word is being displayed in offline mode."
    }

def create_hindi_word_data(word):
    """Create Hindi word data structure"""
    return {
        'word': word,
        'pronunciation': f"/{word}/",
        'audio': "",
        'partOfSpeech': ['संज्ञा'],
        'definitions': [{
            'definition': f"{word} का अर्थ",
            'example': f"{word} का उदाहरण वाक्य।",
            'partOfSpeech': 'संज्ञा'
        }],
        'synonyms': [],
        'antonyms': [],
        'language': 'hi',
        'origin': f"{word} की उत्पत्ति",
        'funFact': f"{word} के बारे में रोचक तथ्य"
    }

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/daily-word')
def daily_word():
    """Get daily word based on current date"""
    language = request.args.get('lang', 'en')
    
    # Use date as seed for consistent daily word
    today = datetime.now().date()
    random.seed(today.toordinal())
    
    if language == 'hi':
        word = random.choice(HINDI_WORDS)
    else:
        word = random.choice(ENGLISH_WORDS)
    
    word_data = get_word_definition(word, language)
    word_data['date'] = today.isoformat()
    
    return jsonify(word_data)

@app.route('/api/search-word')
def search_word():
    """Search for a specific word"""
    word = request.args.get('word', '').strip().lower()
    language = request.args.get('lang', 'en')
    
    if not word:
        return jsonify({'error': 'Word parameter is required'}), 400
    
    word_data = get_word_definition(word, language)
    return jsonify(word_data)

@app.route('/api/random-word')
def random_word():
    """Get a random word"""
    language = request.args.get('lang', 'en')
    level = request.args.get('level', 'intermediate')  # beginner, intermediate, advanced
    
    if language == 'hi':
        word = random.choice(HINDI_WORDS)
    else:
        # Filter words by level (simple implementation)
        if level == 'beginner':
            word_list = [w for w in ENGLISH_WORDS if len(w) <= 8]
        elif level == 'advanced':
            word_list = [w for w in ENGLISH_WORDS if len(w) > 10]
        else:
            word_list = ENGLISH_WORDS
        
        word = random.choice(word_list if word_list else ENGLISH_WORDS)
    
    word_data = get_word_definition(word, language)
    return jsonify(word_data)

@app.route('/api/quiz-words')
def quiz_words():
    """Generate quiz questions"""
    language = request.args.get('lang', 'en')
    count = int(request.args.get('count', 5))
    
    quiz_questions = []
    word_list = HINDI_WORDS if language == 'hi' else ENGLISH_WORDS
    selected_words = random.sample(word_list, min(count, len(word_list)))
    
    for word in selected_words:
        word_data = get_word_definition(word, language)
        
        # Generate multiple choice options
        other_words = [w for w in word_list if w != word]
        wrong_options = random.sample(other_words, 3)
        options = [word] + wrong_options
        random.shuffle(options)
        
        question = {
            'id': len(quiz_questions) + 1,
            'question': f"What is the meaning of '{word}'?",
            'word': word,
            'definition': word_data['definitions'][0]['definition'] if word_data['definitions'] else f"Definition of {word}",
            'options': options,
            'correct': word,
            'explanation': word_data['definitions'][0]['definition'] if word_data['definitions'] else f"Definition of {word}"
        }
        quiz_questions.append(question)
    
    return jsonify({'questions': quiz_questions})

@app.route('/api/translate')
def translate_word():
    """Translate word between English and Hindi"""
    word = request.args.get('word', '').strip()
    from_lang = request.args.get('from', 'en')
    to_lang = request.args.get('to', 'hi')
    
    if not word:
        return jsonify({'error': 'Word parameter is required'}), 400
    
    # Simple translation mapping (in production, use proper translation API)
    translations = {
        'hello': 'नमस्ते',
        'love': 'प्रेम',
        'peace': 'शांति',
        'happiness': 'खुशी',
        'wisdom': 'बुद्धि',
        'नमस्ते': 'hello',
        'प्रेम': 'love',
        'शांति': 'peace',
        'खुशी': 'happiness',
        'बुद्धि': 'wisdom'
    }
    
    translated = translations.get(word.lower(), f"Translation not available for '{word}'")
    
    return jsonify({
        'original': word,
        'translated': translated,
        'from_language': from_lang,
        'to_language': to_lang
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
