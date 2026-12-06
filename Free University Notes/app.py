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
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory storage for notes (in production, use a proper database)
notes_storage = []

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_type(filename):
    if filename:
        ext = filename.rsplit('.', 1)[1].lower()
        if ext == 'pdf':
            return 'pdf'
        elif ext in {'png', 'jpg', 'jpeg', 'gif'}:
            return 'image'
    return None


@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/notes', methods=['GET'])
def get_notes():
    """Get all notes"""
    try:
        return jsonify({'success': True, 'notes': notes_storage})
    except Exception as e:
        logging.error(f"Error getting notes: {e}")
        return jsonify({'success': False, 'error': 'Failed to retrieve notes'}), 500

@app.route('/api/notes', methods=['POST'])
def create_note():
    """Create a new note"""
    try:
        # Get form data
        title = request.form.get('title', '').strip()
        subject = request.form.get('subject', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        if not title or not subject or not description:
            return jsonify({
                'success': False, 
                'error': 'Title, subject, and description are required'
            }), 400
        
        # Handle file upload
        file_path = None
        file_type = None
        original_filename = None
        
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename and allowed_file(file.filename):
                # Check file size
                file.seek(0, os.SEEK_END)
                file_size = file.tell()
                file.seek(0)
                
                if file_size > MAX_FILE_SIZE:
                    return jsonify({
                        'success': False, 
                        'error': 'File size exceeds 10MB limit'
                    }), 400
                
                # Save file with unique name
                original_filename = secure_filename(file.filename)
                file_extension = original_filename.rsplit('.', 1)[1].lower()
                unique_filename = f"{uuid.uuid4()}.{file_extension}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                file_type = get_file_type(original_filename)
            elif file and file.filename:
                return jsonify({
                    'success': False, 
                    'error': 'Invalid file type. Only images (PNG, JPG, JPEG, GIF) and PDFs are allowed'
                }), 400
        
        # Create note
        note = {
            'id': str(uuid.uuid4()),
            'title': title,
            'subject': subject,
            'description': description,
            'file_path': file_path,
            'file_type': file_type,
            'original_filename': original_filename,
            'created_at': datetime.now().isoformat(),
            'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
        
        notes_storage.append(note)
        
        return jsonify({
            'success': True, 
            'message': 'Note uploaded successfully',
            'note': note
        })
        
    except Exception as e:
        logging.error(f"Error creating note: {e}")
        return jsonify({'success': False, 'error': 'Failed to create note'}), 500

@app.route('/api/notes/<note_id>', methods=['DELETE'])
def delete_note(note_id):
    """Delete a note"""
    try:
        global notes_storage
        
        # Find note
        note_to_delete = None
        for note in notes_storage:
            if note['id'] == note_id:
                note_to_delete = note
                break
        
        if not note_to_delete:
            return jsonify({'success': False, 'error': 'Note not found'}), 404
        
        # Delete file if exists
        if note_to_delete['file_path'] and os.path.exists(note_to_delete['file_path']):
            try:
                os.remove(note_to_delete['file_path'])
            except Exception as e:
                logging.warning(f"Failed to delete file {note_to_delete['file_path']}: {e}")
        
        # Remove from storage
        notes_storage = [note for note in notes_storage if note['id'] != note_id]
        
        return jsonify({
            'success': True, 
            'message': 'Note deleted successfully'
        })
        
    except Exception as e:
        logging.error(f"Error deleting note: {e}")
        return jsonify({'success': False, 'error': 'Failed to delete note'}), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    try:
        return send_from_directory(UPLOAD_FOLDER, filename)
    except Exception as e:
        logging.error(f"Error serving file {filename}: {e}")
        return jsonify({'error': 'File not found'}), 404

@app.errorhandler(413)
def too_large(e):
    return jsonify({'success': False, 'error': 'File too large. Maximum size is 10MB'}), 413

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
