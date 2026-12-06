import os
import json
import logging
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default-secret-key-for-dev")

# In-memory storage for notes and folders
notes_storage = {}
folders_storage = {"default": {"name": "Default", "notes": []}}
note_counter = 0

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, model="mistralai/Mixtral-8x7B-Instruct-v0.1"):
    """Call Together AI API for various tasks"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return "Error: Unable to process AI request"
    except Exception as e:
        logging.error(f"Together AI API exception: {str(e)}")
        return "Error: AI service temporarily unavailable"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/notes', methods=['GET'])
def get_notes():
    """Get all notes"""
    return jsonify({
        'notes': notes_storage,
        'folders': folders_storage
    })

@app.route('/api/notes', methods=['POST'])
def create_note():
    """Create a new note"""
    global note_counter
    data = request.get_json()
    
    note_counter += 1
    note_id = str(note_counter)
    
    note = {
        'id': note_id,
        'title': data.get('title', 'Untitled Note'),
        'content': data.get('content', ''),
        'tags': data.get('tags', []),
        'folder': data.get('folder', 'default'),
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    notes_storage[note_id] = note
    
    # Add note to folder
    if note['folder'] not in folders_storage:
        folders_storage[note['folder']] = {'name': note['folder'], 'notes': []}
    
    folders_storage[note['folder']]['notes'].append(note_id)
    
    return jsonify(note)

@app.route('/api/notes/<note_id>', methods=['PUT'])
def update_note(note_id):
    """Update an existing note"""
    if note_id not in notes_storage:
        return jsonify({'error': 'Note not found'}), 404
    
    data = request.get_json()
    note = notes_storage[note_id]
    
    # Update note fields
    note['title'] = data.get('title', note['title'])
    note['content'] = data.get('content', note['content'])
    note['tags'] = data.get('tags', note['tags'])
    note['updated_at'] = datetime.now().isoformat()
    
    # Handle folder change
    old_folder = note['folder']
    new_folder = data.get('folder', old_folder)
    
    if old_folder != new_folder:
        # Remove from old folder
        if old_folder in folders_storage:
            folders_storage[old_folder]['notes'].remove(note_id)
        
        # Add to new folder
        if new_folder not in folders_storage:
            folders_storage[new_folder] = {'name': new_folder, 'notes': []}
        
        folders_storage[new_folder]['notes'].append(note_id)
        note['folder'] = new_folder
    
    return jsonify(note)

@app.route('/api/notes/<note_id>', methods=['DELETE'])
def delete_note(note_id):
    """Delete a note"""
    if note_id not in notes_storage:
        return jsonify({'error': 'Note not found'}), 404
    
    note = notes_storage[note_id]
    folder = note['folder']
    
    # Remove from folder
    if folder in folders_storage:
        folders_storage[folder]['notes'].remove(note_id)
    
    # Delete note
    del notes_storage[note_id]
    
    return jsonify({'message': 'Note deleted successfully'})

@app.route('/api/folders', methods=['POST'])
def create_folder():
    """Create a new folder"""
    data = request.get_json()
    folder_name = data.get('name', '').strip()
    
    if not folder_name:
        return jsonify({'error': 'Folder name is required'}), 400
    
    if folder_name in folders_storage:
        return jsonify({'error': 'Folder already exists'}), 400
    
    folders_storage[folder_name] = {'name': folder_name, 'notes': []}
    return jsonify({'message': 'Folder created successfully'})

@app.route('/api/search', methods=['POST'])
def search_notes():
    """Search notes by title, content, or tags"""
    data = request.get_json()
    query = data.get('query', '').lower()
    
    if not query:
        return jsonify({'results': []})
    
    results = []
    for note_id, note in notes_storage.items():
        if (query in note['title'].lower() or 
            query in note['content'].lower() or 
            any(query in tag.lower() for tag in note['tags'])):
            results.append(note)
    
    return jsonify({'results': results})

@app.route('/api/ai/summarize', methods=['POST'])
def ai_summarize():
    """AI-powered note summarization"""
    data = request.get_json()
    content = data.get('content', '')
    
    if not content:
        return jsonify({'error': 'No content provided'}), 400
    
    prompt = f"Please provide a concise summary of the following note content:\n\n{content}"
    summary = call_together_ai(prompt, "mistralai/Mixtral-8x7B-Instruct-v0.1")
    
    return jsonify({'summary': summary})

@app.route('/api/ai/expand', methods=['POST'])
def ai_expand():
    """AI-powered note expansion"""
    data = request.get_json()
    content = data.get('content', '')
    
    if not content:
        return jsonify({'error': 'No content provided'}), 400
    
    prompt = f"Please expand and elaborate on the following note with more details and context:\n\n{content}"
    expanded = call_together_ai(prompt, "mistralai/Mixtral-8x7B-Instruct-v0.1")
    
    return jsonify({'expanded': expanded})

@app.route('/api/ai/search-assistant', methods=['POST'])
def ai_search_assistant():
    """AI-powered search assistant"""
    data = request.get_json()
    query = data.get('query', '')
    
    if not query:
        return jsonify({'error': 'No query provided'}), 400
    
    # Create context from all notes
    notes_context = []
    for note_id, note in notes_storage.items():
        notes_context.append(f"Title: {note['title']}\nContent: {note['content'][:200]}...\nTags: {', '.join(note['tags'])}\nFolder: {note['folder']}")
    
    context = "\n\n".join(notes_context)
    
    prompt = f"""Based on the following notes, please help answer this query: "{query}"

Available notes:
{context}

Please provide a helpful response based on the available notes. If you can't find relevant information, please say so."""
    
    response = call_together_ai(prompt, "mistralai/Mixtral-8x7B-Instruct-v0.1")
    
    return jsonify({'response': response})

@app.route('/api/ai/explain', methods=['POST'])
def ai_explain():
    """AI-powered text explanation"""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    prompt = f"Please explain the following text in simple terms:\n\n{text}"
    explanation = call_together_ai(prompt, "mistralai/Mixtral-8x7B-Instruct-v0.1")
    
    return jsonify({'explanation': explanation})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
