import os
import json
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
import uuid

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "your-secret-key-here")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configuration
UPLOAD_FOLDER = 'uploads'
DATA_FOLDER = 'data'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Sample educational data structure
SUBJECTS_DATA = {
    "Mathematics": {
        "videos": [
            {"title": "Real Numbers - Class 10", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Real Numbers"},
            {"title": "Polynomials - Complete Chapter", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Polynomials"},
            {"title": "Linear Equations in Two Variables", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Linear Equations"},
            {"title": "Quadratic Equations", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Quadratic Equations"},
            {"title": "Arithmetic Progressions", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "AP"},
            {"title": "Coordinate Geometry", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Coordinate Geometry"},
            {"title": "Triangles - Similarity", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Triangles"},
            {"title": "Trigonometry Introduction", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Trigonometry"},
            {"title": "Areas Related to Circles", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Areas"},
            {"title": "Statistics and Probability", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Statistics"}
        ],
        "questions": [
            {"question": "What is the HCF of 12 and 18?", "options": ["2", "3", "6", "9"], "correct": 2},
            {"question": "If 2x + 3 = 7, then x = ?", "options": ["1", "2", "3", "4"], "correct": 1},
            {"question": "The sum of first n natural numbers is:", "options": ["n(n+1)/2", "n(n-1)/2", "n²", "2n"], "correct": 0},
            {"question": "What is the value of sin 30°?", "options": ["1/2", "√3/2", "1", "0"], "correct": 0},
            {"question": "The area of a circle with radius r is:", "options": ["πr", "2πr", "πr²", "4πr²"], "correct": 2}
        ]
    },
    "Science": {
        "videos": [
            {"title": "Light - Reflection and Refraction", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Light"},
            {"title": "Human Eye and Colourful World", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Human Eye"},
            {"title": "Electricity", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Electricity"},
            {"title": "Magnetic Effects of Electric Current", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Magnetism"},
            {"title": "Acids, Bases and Salts", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Acids & Bases"},
            {"title": "Metals and Non-metals", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Metals"},
            {"title": "Life Processes", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Life Processes"},
            {"title": "Control and Coordination", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Control"},
            {"title": "How Do Organisms Reproduce?", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Reproduction"},
            {"title": "Heredity and Evolution", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Evolution"}
        ],
        "questions": [
            {"question": "What is the SI unit of electric current?", "options": ["Volt", "Ampere", "Ohm", "Watt"], "correct": 1},
            {"question": "The pH of pure water is:", "options": ["0", "7", "14", "1"], "correct": 1},
            {"question": "Which gas is produced during photosynthesis?", "options": ["CO₂", "O₂", "N₂", "H₂"], "correct": 1},
            {"question": "The focal length of a concave mirror is:", "options": ["Positive", "Negative", "Zero", "Infinite"], "correct": 1},
            {"question": "Which element is most abundant in Earth's crust?", "options": ["Silicon", "Oxygen", "Aluminum", "Iron"], "correct": 1}
        ]
    },
    "English": {
        "videos": [
            {"title": "First Flight - Chapter 1: A Letter to God", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Letter to God"},
            {"title": "First Flight - Chapter 2: Nelson Mandela", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Nelson Mandela"},
            {"title": "First Flight - Chapter 3: Two Stories about Flying", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Flying Stories"},
            {"title": "First Flight - Chapter 4: From the Diary of Anne Frank", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Anne Frank"},
            {"title": "First Flight - Chapter 5: The Hundred Dresses", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Hundred Dresses"},
            {"title": "Footprints Without Feet - Chapter 1", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Footprints"},
            {"title": "Grammar - Tenses", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Tenses"},
            {"title": "Writing Skills - Letter Writing", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Letter Writing"},
            {"title": "Poetry - Dust of Snow", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Poetry"},
            {"title": "Comprehension Skills", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Comprehension"}
        ],
        "questions": [
            {"question": "Who wrote 'A Letter to God'?", "options": ["G.L. Fuentes", "Roald Dahl", "Lucio C. Rodrigues", "Frederick Forsyth"], "correct": 0},
            {"question": "What does 'apartheid' mean?", "options": ["Unity", "Separation", "Freedom", "Equality"], "correct": 1},
            {"question": "Anne Frank wrote her diary during:", "options": ["World War I", "World War II", "Cold War", "Vietnam War"], "correct": 1},
            {"question": "The main character in 'The Hundred Dresses' is:", "options": ["Wanda", "Peggy", "Maddie", "All of them"], "correct": 0},
            {"question": "Present perfect tense structure is:", "options": ["has/have + V3", "had + V3", "will + V1", "is/am/are + V1"], "correct": 0}
        ]
    },
    "Social Science": {
        "videos": [
            {"title": "The Rise of Nationalism in Europe", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Nationalism"},
            {"title": "Nationalism in India", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Indian Nationalism"},
            {"title": "The Making of a Global World", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Globalization"},
            {"title": "Resources and Development", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Resources"},
            {"title": "Water Resources", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Water"},
            {"title": "Agriculture", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Agriculture"},
            {"title": "Power Sharing", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Power Sharing"},
            {"title": "Federalism", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Federalism"},
            {"title": "Development", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Development"},
            {"title": "Money and Credit", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "Money"}
        ],
        "questions": [
            {"question": "When was the French Revolution?", "options": ["1789", "1799", "1804", "1815"], "correct": 0},
            {"question": "Who founded the Indian National Congress?", "options": ["A.O. Hume", "Dadabhai Naoroji", "W.C. Bonnerjee", "Surendranath Banerjee"], "correct": 0},
            {"question": "What is the main source of irrigation in India?", "options": ["Canals", "Wells", "Tanks", "Monsoon"], "correct": 3},
            {"question": "How many levels of government exist in India?", "options": ["Two", "Three", "Four", "Five"], "correct": 1},
            {"question": "What does GDP stand for?", "options": ["Gross Domestic Product", "General Development Plan", "Global Development Program", "Gross Development Product"], "correct": 0}
        ]
    },
    "Hindi": {
        "videos": [
            {"title": "नेताजी का चश्मा - व्याख्या", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "नेताजी का चश्मा"},
            {"title": "बालगोबिन भगत - चरित्र चित्रण", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "बालगोबिन भगत"},
            {"title": "लखनवी अंदाज - कहानी विश्लेषण", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "लखनवी अंदाज"},
            {"title": "मानवीय करुणा की दिव्य चमक", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "मानवीय करुणा"},
            {"title": "एक कहानी यह भी - आत्मकथा", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "एक कहानी यह भी"},
            {"title": "साखी - कबीर", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "साखी"},
            {"title": "पद - सूरदास", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "पद"},
            {"title": "दोहे - बिहारी", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "दोहे"},
            {"title": "मधुर मधुर मेरे दीपक जल", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "मधुर मधुर"},
            {"title": "व्याकरण - वाच्य", "url": "https://www.youtube.com/embed/dQw4w9WgXcQ", "topic": "वाच्य"}
        ],
        "questions": [
            {"question": "'नेताजी का चश्मा' के लेखक कौन हैं?", "options": ["स्वयं प्रकाश", "यशपाल", "मन्नू भंडारी", "कृष्णा सोबती"], "correct": 0},
            {"question": "कबीर की भाषा क्या थी?", "options": ["खड़ी बोली", "अवधी", "सधुक्कड़ी", "ब्रज"], "correct": 2},
            {"question": "सूरदास के गुरु कौन थे?", "options": ["तुलसीदास", "वल्लभाचार्य", "चैतन्य", "रामानुज"], "correct": 1},
            {"question": "बिहारी किस काल के कवि थे?", "options": ["भक्तिकाल", "रीतिकाल", "आदिकाल", "आधुनिक काल"], "correct": 1},
            {"question": "वाच्य के कितने भेद होते हैं?", "options": ["दो", "तीन", "चार", "पांच"], "correct": 1}
        ]
    }
}

def load_notes():
    """Load notes from JSON file"""
    notes_file = os.path.join(DATA_FOLDER, 'notes.json')
    try:
        with open(notes_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

def save_notes(notes):
    """Save notes to JSON file"""
    notes_file = os.path.join(DATA_FOLDER, 'notes.json')
    with open(notes_file, 'w', encoding='utf-8') as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)

def load_images():
    """Load uploaded images list"""
    images_file = os.path.join(DATA_FOLDER, 'images.json')
    try:
        with open(images_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

def save_images(images):
    """Save images list to JSON file"""
    images_file = os.path.join(DATA_FOLDER, 'images.json')
    with open(images_file, 'w', encoding='utf-8') as f:
        json.dump(images, f, ensure_ascii=False, indent=2)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/subjects')
def get_subjects():
    """Get list of all subjects"""
    return jsonify(list(SUBJECTS_DATA.keys()))

@app.route('/api/subject/<subject_name>')
def get_subject_data(subject_name):
    """Get all data for a specific subject"""
    if subject_name not in SUBJECTS_DATA:
        return jsonify({'error': 'Subject not found'}), 404
    
    return jsonify(SUBJECTS_DATA[subject_name])

@app.route('/api/questions/<subject_name>')
def get_questions(subject_name):
    """Get questions for a specific subject"""
    if subject_name not in SUBJECTS_DATA:
        return jsonify({'error': 'Subject not found'}), 404
    
    questions = SUBJECTS_DATA[subject_name].get('questions', [])
    # Return questions with a limit or pagination could be added here
    return jsonify(questions[:50])  # Limit to 50 questions per request

@app.route('/api/videos/<subject_name>')
def get_videos(subject_name):
    """Get videos for a specific subject"""
    if subject_name not in SUBJECTS_DATA:
        return jsonify({'error': 'Subject not found'}), 404
    
    videos = SUBJECTS_DATA[subject_name].get('videos', [])
    return jsonify(videos)

@app.route('/api/notes', methods=['GET', 'POST'])
def handle_notes():
    """Handle notes - GET to retrieve, POST to add"""
    if request.method == 'GET':
        notes = load_notes()
        return jsonify(notes)
    
    elif request.method == 'POST':
        data = request.get_json()
        if not data or 'content' not in data or 'author' not in data:
            return jsonify({'error': 'Missing required fields'}), 400
        
        notes = load_notes()
        new_note = {
            'id': str(uuid.uuid4()),
            'content': data['content'][:500],  # Limit note length
            'author': data['author'][:50],     # Limit author name length
            'timestamp': datetime.now().isoformat(),
            'subject': data.get('subject', 'General')
        }
        
        notes.insert(0, new_note)  # Add to beginning
        notes = notes[:100]  # Keep only latest 100 notes
        save_notes(notes)
        
        return jsonify({'success': True, 'note': new_note})

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file uploads"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Generate unique filename
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        try:
            file.save(filepath)
            
            # Save image info
            images = load_images()
            image_info = {
                'id': str(uuid.uuid4()),
                'filename': unique_filename,
                'original_name': filename,
                'upload_time': datetime.now().isoformat(),
                'uploader': request.form.get('uploader', 'Anonymous')[:50]
            }
            
            images.insert(0, image_info)  # Add to beginning
            images = images[:50]  # Keep only latest 50 images
            save_images(images)
            
            return jsonify({'success': True, 'image': image_info})
            
        except Exception as e:
            app.logger.error(f"File upload error: {e}")
            return jsonify({'error': 'Upload failed'}), 500
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/images')
def get_images():
    """Get list of uploaded images"""
    images = load_images()
    return jsonify(images)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
