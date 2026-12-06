import os
import logging
import json
import base64
import io
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
from PIL import Image
import requests
import pytesseract
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "edusnap-dev-key-2025")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory storage for notes (in production, use a database)
notes_storage = []
chat_history = []

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def call_together_ai(prompt, system_message="You are a helpful AI assistant for educational purposes."):
    """Call Together AI API with the given prompt"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json",
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1,
            "stop": ["<human>", "<assistant>"]
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        return f"AI service temporarily unavailable: {str(e)}"

def extract_text_from_image(image_path):
    """Extract text from image using OCR"""
    try:
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image)
        return text.strip()
    except Exception as e:
        logging.error(f"OCR error: {str(e)}")
        return "Could not extract text from image"

def generate_quiz_from_text(text):
    """Generate quiz questions from text using Together AI"""
    prompt = f"""Based on the following text, generate 5 multiple-choice questions with 4 options each. Format your response as JSON with this structure:
    {{
        "questions": [
            {{
                "question": "Question text",
                "options": ["A", "B", "C", "D"],
                "correct_answer": 0
            }}
        ]
    }}
    
    Text: {text[:2000]}"""
    
    system_message = "You are an expert quiz generator. Always respond with valid JSON format."
    response = call_together_ai(prompt, system_message)
    
    try:
        return json.loads(response)
    except:
        return {"questions": [{"question": "Quiz generation failed", "options": ["Try again", "Later", "Skip", "Exit"], "correct_answer": 0}]}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/upload_note', methods=['POST'])
def upload_note():
    """Upload and process a note"""
    try:
        title = request.form.get('title', 'Untitled Note')
        content = request.form.get('content', '')
        tags = request.form.get('tags', '').split(',')
        tags = [tag.strip() for tag in tags if tag.strip()]
        
        # Handle file upload
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                
                # Extract text from image if it's an image file
                if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
                    extracted_text = extract_text_from_image(file_path)
                    if extracted_text:
                        content += f"\n\n--- Extracted Text ---\n{extracted_text}"
        
        # Generate AI summary if content is provided
        summary = ""
        if content:
            summary_prompt = f"Summarize the following educational content in 3-4 bullet points:\n\n{content[:1500]}"
            summary = call_together_ai(summary_prompt, "You are an expert at creating concise educational summaries.")
        
        # Create note object
        note = {
            'id': len(notes_storage) + 1,
            'title': title,
            'content': content,
            'summary': summary,
            'tags': tags,
            'created_at': datetime.now().isoformat(),
            'likes': 0,
            'comments': []
        }
        
        notes_storage.append(note)
        
        return jsonify({'success': True, 'note': note})
    
    except Exception as e:
        logging.error(f"Upload error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_notes')
def get_notes():
    """Get all notes"""
    search_query = request.args.get('search', '').lower()
    tag_filter = request.args.get('tag', '').lower()
    
    filtered_notes = notes_storage
    
    if search_query:
        filtered_notes = [note for note in filtered_notes 
                         if search_query in note['title'].lower() or 
                            search_query in note['content'].lower()]
    
    if tag_filter:
        filtered_notes = [note for note in filtered_notes 
                         if any(tag_filter in tag.lower() for tag in note['tags'])]
    
    return jsonify({'notes': filtered_notes})

@app.route('/generate_quiz/<int:note_id>')
def generate_quiz(note_id):
    """Generate quiz for a specific note"""
    try:
        note = next((n for n in notes_storage if n['id'] == note_id), None)
        if not note:
            return jsonify({'error': 'Note not found'})
        
        quiz_data = generate_quiz_from_text(note['content'])
        return jsonify(quiz_data)
    
    except Exception as e:
        logging.error(f"Quiz generation error: {str(e)}")
        return jsonify({'error': str(e)})

@app.route('/ask_ai', methods=['POST'])
def ask_ai():
    """AI chatbot for doubt solving"""
    try:
        data = request.get_json()
        question = data.get('question', '')
        note_id = data.get('note_id')
        
        context = ""
        if note_id:
            note = next((n for n in notes_storage if n['id'] == note_id), None)
            if note:
                context = f"Context from note '{note['title']}':\n{note['content'][:1000]}\n\n"
        
        prompt = f"{context}Student question: {question}\n\nProvide a helpful, educational answer."
        system_message = "You are an expert tutor who explains concepts clearly and helps students understand difficult topics."
        
        response = call_together_ai(prompt, system_message)
        
        # Store in chat history
        chat_entry = {
            'id': len(chat_history) + 1,
            'question': question,
            'answer': response,
            'timestamp': datetime.now().isoformat(),
            'note_id': note_id
        }
        chat_history.append(chat_entry)
        
        return jsonify({'success': True, 'answer': response})
    
    except Exception as e:
        logging.error(f"AI chat error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_chat_history')
def get_chat_history():
    """Get chat history"""
    return jsonify({'chat_history': chat_history})

@app.route('/like_note/<int:note_id>', methods=['POST'])
def like_note(note_id):
    """Like a note"""
    try:
        note = next((n for n in notes_storage if n['id'] == note_id), None)
        if note:
            note['likes'] += 1
            return jsonify({'success': True, 'likes': note['likes']})
        return jsonify({'success': False, 'error': 'Note not found'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/add_comment/<int:note_id>', methods=['POST'])
def add_comment(note_id):
    """Add comment to a note"""
    try:
        data = request.get_json()
        comment_text = data.get('comment', '')
        
        note = next((n for n in notes_storage if n['id'] == note_id), None)
        if note:
            comment = {
                'id': len(note['comments']) + 1,
                'text': comment_text,
                'timestamp': datetime.now().isoformat(),
                'author': 'Anonymous'  # Since no auth system
            }
            note['comments'].append(comment)
            return jsonify({'success': True, 'comment': comment})
        return jsonify({'success': False, 'error': 'Note not found'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/capture_image', methods=['POST'])
def capture_image():
    """Process captured image from camera"""
    try:
        data = request.get_json()
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'success': False, 'error': 'No image data provided'})
        
        # Remove data URL prefix
        if image_data.startswith('data:image'):
            image_data = image_data.split(',')[1]
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        # Save temporary image
        temp_filename = f"temp_capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
        image.save(temp_path)
        
        # Extract text using OCR
        extracted_text = extract_text_from_image(temp_path)
        
        # Generate AI summary
        summary = ""
        if extracted_text:
            summary_prompt = f"Clean up and summarize this extracted text from a handwritten note:\n\n{extracted_text}"
            summary = call_together_ai(summary_prompt, "You are an expert at cleaning up and organizing handwritten notes.")
        
        # Clean up temp file
        os.remove(temp_path)
        
        return jsonify({
            'success': True, 
            'extracted_text': extracted_text,
            'summary': summary
        })
    
    except Exception as e:
        logging.error(f"Image capture error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
