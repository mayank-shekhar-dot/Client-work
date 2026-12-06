import os
import logging
import json
import base64
from datetime import datetime
from io import BytesIO
from PIL import Image
import google.generativeai as genai
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "visual-learning-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure Gemini API
genai.configure(api_key=os.environ.get("GEMINI_API_KEY", "AIzaSyAC9pIk15FtKK-ajkue6NfZhyxMyNt6R34"))
model = genai.GenerativeModel('gemini-pro')

# In-memory storage for infographics and user data
infographics_db = []
uploaded_infographics = []
comments_db = []
ratings_db = []
quiz_data = {}

# Predefined infographics with stock photos
initial_infographics = [
    {
        "id": 1,
        "title": "Educational Infographic 1",
        "subject": "Education",
        "topic": "Learning Methods",
        "description": "Visual representation of different learning methods and their effectiveness",
        "image_url": "https://pixabay.com/get/g90886dd131b3430b31aae348cb0fa21da62f9e323e35d371f4f2a0d79359c9a62b89e616b9c33a0ad6bc84607c481f1d6422ef0c8ab3c4b1d0fad64daae243b6_1280.jpg",
        "language": "English",
        "approved": True,
        "created_at": datetime.now(),
        "rating": 4.5,
        "downloads": 156
    },
    {
        "id": 2,
        "title": "DNA Structure Diagram",
        "subject": "Science",
        "topic": "Biology",
        "description": "Detailed diagram showing the structure of DNA and its components",
        "image_url": "https://pixabay.com/get/g38f18856824d1bd6e1b114fbf6c9c7cde90179debfe25fd718855eabcea8b7cb84dffad46031c8f5067f467efa585ab2cb55209cdbb1bf10a19ec51741b2d7b9_1280.jpg",
        "language": "English",
        "approved": True,
        "created_at": datetime.now(),
        "rating": 4.8,
        "downloads": 234
    },
    {
        "id": 3,
        "title": "Mathematical Equations",
        "subject": "Math",
        "topic": "Algebra",
        "description": "Visual guide to solving algebraic equations with step-by-step process",
        "image_url": "https://pixabay.com/get/gede61451a5c2d0c6721d671f7cd5b07a5eec7207b400caf3357682af1208e743eb85c4d6f715f12e71dbe6e522e23a2a9d62564ed6731e56c18f3dbac530f0c3_1280.jpg",
        "language": "English",
        "approved": True,
        "created_at": datetime.now(),
        "rating": 4.3,
        "downloads": 187
    },
    {
        "id": 4,
        "title": "Ancient History Timeline",
        "subject": "History",
        "topic": "Ancient Civilizations",
        "description": "Timeline of major ancient civilizations and their contributions",
        "image_url": "https://pixabay.com/get/g159d72bba7ef246d75f28bbde479e0b24fb680165095fc231500c7d51c4354f3cb607be085e39f9d43f5d2900f8de00406113ae79f93577fb6b21c28a141da23_1280.jpg",
        "language": "English",
        "approved": True,
        "created_at": datetime.now(),
        "rating": 4.6,
        "downloads": 298
    }
]

# Initialize database with predefined infographics
infographics_db.extend(initial_infographics)

# Generate quiz questions using Gemini API
def generate_quiz_questions(title, subject, description):
    try:
        prompt = f"""Generate 3 multiple choice questions based on this infographic:
        Title: {title}
        Subject: {subject}
        Description: {description}
        
        Format the response as JSON with this structure:
        {{
            "questions": [
                {{
                    "question": "Question text",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct": 0
                }}
            ]
        }}
        """
        
        response = model.generate_content(prompt)
        quiz_data_text = response.text.strip()
        
        # Clean up the response text
        if quiz_data_text.startswith('```json'):
            quiz_data_text = quiz_data_text[7:-3]
        elif quiz_data_text.startswith('```'):
            quiz_data_text = quiz_data_text[3:-3]
            
        return json.loads(quiz_data_text)
    except Exception as e:
        logging.error(f"Error generating quiz: {e}")
        return {
            "questions": [
                {
                    "question": f"What is the main topic of this {subject} infographic?",
                    "options": [subject, "Geography", "Literature", "Art"],
                    "correct": 0
                }
            ]
        }

# Route to serve the main page
@app.route('/')
def home():
    return render_template('index.html')

# API endpoint to get all infographics
@app.route('/api/infographics')
def get_infographics():
    subject_filter = request.args.get('subject', '')
    search_query = request.args.get('search', '').lower()
    language = request.args.get('language', 'English')
    
    filtered_infographics = []
    for infographic in infographics_db:
        if not infographic.get('approved', False):
            continue
            
        if subject_filter and infographic['subject'] != subject_filter:
            continue
            
        if language and infographic.get('language', 'English') != language:
            continue
            
        if search_query:
            searchable_text = f"{infographic['title']} {infographic['description']} {infographic['topic']}".lower()
            if search_query not in searchable_text:
                continue
        
        filtered_infographics.append(infographic)
    
    return jsonify(filtered_infographics)

# API endpoint to get quiz questions for an infographic
@app.route('/api/quiz/<int:infographic_id>')
def get_quiz(infographic_id):
    infographic = next((item for item in infographics_db if item['id'] == infographic_id), None)
    if not infographic:
        return jsonify({'error': 'Infographic not found'}), 404
    
    if infographic_id not in quiz_data:
        quiz_data[infographic_id] = generate_quiz_questions(
            infographic['title'],
            infographic['subject'],
            infographic['description']
        )
    
    return jsonify(quiz_data[infographic_id])

# API endpoint to upload infographic
@app.route('/api/upload', methods=['POST'])
def upload_infographic():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file type
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        if not ('.' in file.filename and file.filename.rsplit('.', 1)[1].lower() in allowed_extensions):
            return jsonify({'error': 'Invalid file type. Please upload an image file.'}), 400
        
        # Get form data
        title = request.form.get('title', '')
        subject = request.form.get('subject', '')
        topic = request.form.get('topic', '')
        description = request.form.get('description', '')
        language = request.form.get('language', 'English')
        
        if not all([title, subject, description]):
            return jsonify({'error': 'Title, subject, and description are required'}), 400
        
        # Process image
        image = Image.open(file.stream)
        
        # Convert to RGB if necessary
        if image.mode in ('RGBA', 'P'):
            image = image.convert('RGB')
        
        # Resize image if too large
        max_size = (1200, 1200)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Convert to base64 for storage
        buffered = BytesIO()
        image.save(buffered, format="JPEG", quality=85)
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        # Create new infographic entry
        new_infographic = {
            'id': len(infographics_db) + len(uploaded_infographics) + 1,
            'title': title,
            'subject': subject,
            'topic': topic,
            'description': description,
            'image_data': img_str,
            'language': language,
            'approved': False,  # Requires approval
            'created_at': datetime.now(),
            'rating': 0,
            'downloads': 0
        }
        
        uploaded_infographics.append(new_infographic)
        logging.info(f"New infographic uploaded: {title}")
        
        return jsonify({'message': 'Infographic uploaded successfully! It will be reviewed before publication.'}), 200
        
    except Exception as e:
        logging.error(f"Upload error: {e}")
        return jsonify({'error': 'Failed to upload infographic'}), 500

# API endpoint to approve uploaded infographics (admin function)
@app.route('/api/approve/<int:infographic_id>', methods=['POST'])
def approve_infographic(infographic_id):
    infographic = next((item for item in uploaded_infographics if item['id'] == infographic_id), None)
    if not infographic:
        return jsonify({'error': 'Infographic not found'}), 404
    
    infographic['approved'] = True
    infographics_db.append(infographic)
    uploaded_infographics.remove(infographic)
    
    return jsonify({'message': 'Infographic approved successfully'})

# API endpoint to get pending uploads (admin function)
@app.route('/api/pending')
def get_pending():
    return jsonify(uploaded_infographics)

# API endpoint to rate an infographic
@app.route('/api/rate/<int:infographic_id>', methods=['POST'])
def rate_infographic(infographic_id):
    data = request.get_json()
    rating = data.get('rating', 0)
    
    if not (1 <= rating <= 5):
        return jsonify({'error': 'Rating must be between 1 and 5'}), 400
    
    infographic = next((item for item in infographics_db if item['id'] == infographic_id), None)
    if not infographic:
        return jsonify({'error': 'Infographic not found'}), 404
    
    # Store rating
    user_id = session.get('user_id', 'anonymous')
    rating_entry = {
        'infographic_id': infographic_id,
        'user_id': user_id,
        'rating': rating,
        'created_at': datetime.now()
    }
    
    # Remove existing rating from same user
    ratings_db[:] = [r for r in ratings_db if not (r['infographic_id'] == infographic_id and r['user_id'] == user_id)]
    ratings_db.append(rating_entry)
    
    # Calculate average rating
    infographic_ratings = [r['rating'] for r in ratings_db if r['infographic_id'] == infographic_id]
    if infographic_ratings:
        infographic['rating'] = sum(infographic_ratings) / len(infographic_ratings)
    
    return jsonify({'message': 'Rating submitted successfully', 'new_rating': infographic['rating']})

# API endpoint to add comment
@app.route('/api/comment/<int:infographic_id>', methods=['POST'])
def add_comment(infographic_id):
    data = request.get_json()
    comment_text = data.get('comment', '').strip()
    
    if not comment_text:
        return jsonify({'error': 'Comment cannot be empty'}), 400
    
    infographic = next((item for item in infographics_db if item['id'] == infographic_id), None)
    if not infographic:
        return jsonify({'error': 'Infographic not found'}), 404
    
    user_id = session.get('user_id', 'anonymous')
    comment = {
        'id': len(comments_db) + 1,
        'infographic_id': infographic_id,
        'user_id': user_id,
        'comment': comment_text,
        'created_at': datetime.now()
    }
    
    comments_db.append(comment)
    
    return jsonify({'message': 'Comment added successfully', 'comment': comment})

# API endpoint to get comments for an infographic
@app.route('/api/comments/<int:infographic_id>')
def get_comments(infographic_id):
    infographic_comments = [
        {
            'id': c['id'],
            'user_id': c['user_id'],
            'comment': c['comment'],
            'created_at': c['created_at'].isoformat()
        }
        for c in comments_db if c['infographic_id'] == infographic_id
    ]
    
    return jsonify(infographic_comments)

# API endpoint to download infographic
@app.route('/api/download/<int:infographic_id>')
def download_infographic(infographic_id):
    infographic = next((item for item in infographics_db if item['id'] == infographic_id), None)
    if not infographic:
        return jsonify({'error': 'Infographic not found'}), 404
    
    # Increment download count
    infographic['downloads'] = infographic.get('downloads', 0) + 1
    
    # If it's a base64 image, convert it back
    if 'image_data' in infographic:
        img_data = base64.b64decode(infographic['image_data'])
        return send_file(
            BytesIO(img_data),
            mimetype='image/jpeg',
            as_attachment=True,
            download_name=f"{secure_filename(infographic['title'])}.jpg"
        )
    
    return jsonify({'error': 'Image not available for download'}), 404

# API endpoint to get subjects
@app.route('/api/subjects')
def get_subjects():
    subjects = list(set(item['subject'] for item in infographics_db if item.get('approved', False)))
    return jsonify(subjects)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
