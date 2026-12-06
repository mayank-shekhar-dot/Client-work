import os
import logging
import json
import uuid
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, redirect, url_for, flash, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key_change_in_production")

# In-memory storage for ideas (resets on server restart)
ideas_storage = []
categories = ["General", "Innovation", "Business", "Technology", "Creative", "Research"]
statuses = ["New", "In Progress", "Refined", "Approved"]

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def enhance_idea_with_ai(idea_text):
    """Enhance an idea using Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        prompt = f"""
        Expand and enhance the following idea into a comprehensive concept. 
        Provide additional details, potential implementations, benefits, and considerations.
        Keep the response concise but thorough (max 500 words).
        
        Original idea: {idea_text}
        """
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 500,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            enhanced_text = result['choices'][0]['message']['content'].strip()
            return enhanced_text
        else:
            logging.error(f"Together AI API error: {response.status_code} - {response.text}")
            return f"Enhanced version: {idea_text} (AI enhancement temporarily unavailable)"
            
    except Exception as e:
        logging.error(f"Error enhancing idea with AI: {str(e)}")
        return f"Enhanced version: {idea_text} (AI enhancement error: {str(e)})"

def suggest_category_with_ai(idea_text):
    """Suggest a category for an idea using Together AI"""
    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        prompt = f"""
        Based on the following idea, suggest the most appropriate category from this list:
        {', '.join(categories)}
        
        Respond with only the category name, nothing else.
        
        Idea: {idea_text}
        """
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 20,
            "temperature": 0.3
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            suggested_category = result['choices'][0]['message']['content'].strip()
            # Validate the suggestion is in our categories list
            if suggested_category in categories:
                return suggested_category
        
        return "General"  # Default fallback
            
    except Exception as e:
        logging.error(f"Error suggesting category with AI: {str(e)}")
        return "General"  # Default fallback

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ideas', methods=['GET'])
def get_ideas():
    """Get all ideas"""
    return jsonify(ideas_storage)

@app.route('/api/ideas', methods=['POST'])
def create_idea():
    """Create a new idea"""
    try:
        data = request.get_json()
        
        idea_text = data.get('text', '').strip()
        if not idea_text:
            return jsonify({'error': 'Idea text is required'}), 400
        
        # Create new idea
        new_idea = {
            'id': str(uuid.uuid4()),
            'text': idea_text,
            'enhanced_text': '',
            'category': data.get('category', 'General'),
            'status': data.get('status', 'New'),
            'priority': int(data.get('priority', 1)),
            'tags': data.get('tags', []),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Auto-suggest category if not provided
        if data.get('category') == 'General' or not data.get('category'):
            suggested_category = suggest_category_with_ai(idea_text)
            new_idea['category'] = suggested_category
        
        # Enhance with AI if requested
        if data.get('enhance_with_ai', False):
            new_idea['enhanced_text'] = enhance_idea_with_ai(idea_text)
        
        ideas_storage.append(new_idea)
        
        return jsonify(new_idea), 201
        
    except Exception as e:
        logging.error(f"Error creating idea: {str(e)}")
        return jsonify({'error': f'Failed to create idea: {str(e)}'}), 500

@app.route('/api/ideas/<idea_id>', methods=['PUT'])
def update_idea(idea_id):
    """Update an existing idea"""
    try:
        data = request.get_json()
        
        # Find the idea
        idea = next((i for i in ideas_storage if i['id'] == idea_id), None)
        if not idea:
            return jsonify({'error': 'Idea not found'}), 404
        
        # Update fields
        if 'text' in data:
            idea['text'] = data['text']
        if 'category' in data:
            idea['category'] = data['category']
        if 'status' in data:
            idea['status'] = data['status']
        if 'priority' in data:
            idea['priority'] = int(data['priority'])
        if 'tags' in data:
            idea['tags'] = data['tags']
        
        idea['updated_at'] = datetime.now().isoformat()
        
        # Re-enhance with AI if requested
        if data.get('enhance_with_ai', False):
            idea['enhanced_text'] = enhance_idea_with_ai(idea['text'])
        
        return jsonify(idea)
        
    except Exception as e:
        logging.error(f"Error updating idea: {str(e)}")
        return jsonify({'error': f'Failed to update idea: {str(e)}'}), 500

@app.route('/api/ideas/<idea_id>', methods=['DELETE'])
def delete_idea(idea_id):
    """Delete an idea"""
    try:
        global ideas_storage
        ideas_storage = [i for i in ideas_storage if i['id'] != idea_id]
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error deleting idea: {str(e)}")
        return jsonify({'error': f'Failed to delete idea: {str(e)}'}), 500

@app.route('/api/enhance/<idea_id>', methods=['POST'])
def enhance_idea(idea_id):
    """Enhance a specific idea with AI"""
    try:
        idea = next((i for i in ideas_storage if i['id'] == idea_id), None)
        if not idea:
            return jsonify({'error': 'Idea not found'}), 404
        
        enhanced_text = enhance_idea_with_ai(idea['text'])
        idea['enhanced_text'] = enhanced_text
        idea['updated_at'] = datetime.now().isoformat()
        
        return jsonify({'enhanced_text': enhanced_text})
        
    except Exception as e:
        logging.error(f"Error enhancing idea: {str(e)}")
        return jsonify({'error': f'Failed to enhance idea: {str(e)}'}), 500

@app.route('/api/export/csv')
def export_csv():
    """Export ideas as CSV"""
    try:
        import csv
        from io import StringIO
        
        output = StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['ID', 'Text', 'Enhanced Text', 'Category', 'Status', 'Priority', 'Tags', 'Created At'])
        
        # Write data
        for idea in ideas_storage:
            writer.writerow([
                idea['id'],
                idea['text'],
                idea.get('enhanced_text', ''),
                idea['category'],
                idea['status'],
                idea['priority'],
                ', '.join(idea.get('tags', [])),
                idea['created_at']
            ])
        
        return output.getvalue(), 200, {
            'Content-Type': 'text/csv',
            'Content-Disposition': 'attachment; filename=ideas.csv'
        }
        
    except Exception as e:
        logging.error(f"Error exporting CSV: {str(e)}")
        return jsonify({'error': f'Failed to export CSV: {str(e)}'}), 500

@app.route('/api/categories')
def get_categories():
    """Get all available categories"""
    return jsonify(categories)

@app.route('/api/statuses')
def get_statuses():
    """Get all available statuses"""
    return jsonify(statuses)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
