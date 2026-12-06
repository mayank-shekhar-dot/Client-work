from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import json
import os
import uuid
from datetime import datetime

app = Flask(__name__)
CORS(app)

# In-memory storage for memes
memes_storage = []
user_storage = []

# Meme templates
MEME_TEMPLATES = [
    {
        'id': 'drake',
        'name': 'Drake',
        'url': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    },
    {
        'id': 'distracted',
        'name': 'Distracted BF',
        'url': 'https://images.unsplash.com/photo-1513475382585-d06e58bcb0e0?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    },
    {
        'id': 'woman-cat',
        'name': 'Woman vs Cat',
        'url': 'https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    },
    {
        'id': 'success-kid',
        'name': 'Success Kid',
        'url': 'https://images.unsplash.com/photo-1544717297-fa95b6ee9643?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    },
    {
        'id': 'two-buttons',
        'name': 'Two Buttons',
        'url': 'https://images.unsplash.com/photo-1507591064344-4c6ce005b128?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    },
    {
        'id': 'brain',
        'name': 'Expanding Brain',
        'url': 'https://images.unsplash.com/photo-1559757148-5c350d0d3c56?ixlib=rb-4.0.3&w=500&h=500&fit=crop'
    }
]

@app.route('/')
def index():
    return render_template('index.html')
    

@app.route('/api/templates', methods=['GET'])
def get_templates():
    return jsonify(MEME_TEMPLATES)

@app.route('/api/memes', methods=['GET'])
def get_memes():
    return jsonify(memes_storage)

@app.route('/api/memes', methods=['POST'])
def create_meme():
    data = request.get_json()
    
    meme = {
        'id': str(uuid.uuid4()),
        'title': data.get('title', 'Untitled Meme'),
        'imageUrl': data.get('imageUrl', ''),
        'topText': data.get('topText', ''),
        'bottomText': data.get('bottomText', ''),
        'templateType': data.get('templateType', ''),
        'likes': 0,
        'createdAt': datetime.now().isoformat()
    }
    
    memes_storage.append(meme)
    return jsonify(meme), 201

@app.route('/api/memes/<meme_id>/like', methods=['POST'])
def like_meme(meme_id):
    for meme in memes_storage:
        if meme['id'] == meme_id:
            meme['likes'] += 1
            return jsonify(meme)
    return jsonify({'error': 'Meme not found'}), 404

@app.route('/api/ai-caption', methods=['POST'])
def generate_ai_caption():
    # Mock AI caption generation
    captions = [
        "When you try to explain something simple but it gets complicated",
        "Me vs. My responsibilities",
        "Expectations vs. Reality",
        "When you finally understand the joke",
        "Monday mood vs. Friday mood",
        "Me pretending to work vs. Actually working",
        "When someone asks if you're okay but you're not",
        "Trying to adult vs. Being an adult"
    ]
    
    import random
    return jsonify({'caption': random.choice(captions)})

if __name__ == '__main__':
    # Add some sample memes
    sample_memes = [
        {
            'id': '1',
            'title': 'Drake Meme',
            'imageUrl': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?ixlib=rb-4.0.3&w=500&h=500&fit=crop',
            'topText': 'SMALL BRAIN',
            'bottomText': 'BIG BRAIN',
            'templateType': 'drake',
            'likes': 142,
            'createdAt': datetime.now().isoformat()
        },
        {
            'id': '2',
            'title': 'Success Kid',
            'imageUrl': 'https://images.unsplash.com/photo-1544717297-fa95b6ee9643?ixlib=rb-4.0.3&w=500&h=500&fit=crop',
            'topText': 'FIXED THE BUG',
            'bottomText': 'ON FRIDAY NIGHT',
            'templateType': 'success-kid',
            'likes': 98,
            'createdAt': datetime.now().isoformat()
        },
        {
            'id': '3',
            'title': 'Cat Meme',
            'imageUrl': 'https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-4.0.3&w=500&h=500&fit=crop',
            'topText': 'WHEN YOU SEE',
            'bottomText': 'A GOOD MEME',
            'templateType': 'woman-cat',
            'likes': 87,
            'createdAt': datetime.now().isoformat()
        }
    ]
    
    memes_storage.extend(sample_memes)
    
    app.run(host='0.0.0.0', port=5000, debug=True)