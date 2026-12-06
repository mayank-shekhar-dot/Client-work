import os
import json
import csv
import io
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, make_response, send_file, send_from_directory
import requests

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "flashcard_secret_key_2024")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

class FlashcardManager:
    """Manages flashcard operations and spaced repetition logic"""
    
    @staticmethod
    def calculate_next_review(difficulty, streak):
        """Calculate next review date based on spaced repetition algorithm"""
        intervals = {
            'easy': [1, 3, 7, 14, 30, 60, 120],
            'medium': [1, 2, 4, 8, 16, 32, 64],
            'hard': [1, 1, 2, 3, 5, 8, 13]
        }
        
        interval_list = intervals.get(difficulty, intervals['medium'])
        interval_index = min(streak, len(interval_list) - 1)
        days_to_add = interval_list[interval_index]
        
        next_review = datetime.now() + timedelta(days=days_to_add)
        return next_review.isoformat()

    @staticmethod
    def generate_flashcards_with_ai(topic_text):
        """Generate flashcards using Together AI"""
        try:
            headers = {
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            }
            
            prompt = f"""Generate 10 simple flashcards (question + answer) from the following topic or text. 
            Format your response as a JSON array where each object has "front" and "back" properties.
            Make the questions clear and concise, and answers informative but brief.
            
            Topic/Text: {topic_text}
            
            Response format:
            [
                {{"front": "Question 1", "back": "Answer 1"}},
                {{"front": "Question 2", "back": "Answer 2"}},
                ...
            ]"""
            
            data = {
                "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 2000,
                "temperature": 0.7
            }
            
            response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                
                # Try to extract JSON from the response
                try:
                    # Find JSON array in the response
                    start_idx = content.find('[')
                    end_idx = content.rfind(']') + 1
                    if start_idx != -1 and end_idx != 0:
                        json_str = content[start_idx:end_idx]
                        flashcards = json.loads(json_str)
                        return flashcards
                    else:
                        # Fallback: parse line by line
                        return FlashcardManager.parse_ai_response_fallback(content)
                except json.JSONDecodeError:
                    return FlashcardManager.parse_ai_response_fallback(content)
            else:
                logging.error(f"Together AI API error: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logging.error(f"Error generating flashcards with AI: {str(e)}")
            return []
    
    @staticmethod
    def parse_ai_response_fallback(content):
        """Fallback parser for AI response if JSON parsing fails"""
        flashcards = []
        lines = content.split('\n')
        current_card = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Q:') or line.startswith('Question:'):
                if current_card:
                    flashcards.append(current_card)
                current_card = {'front': line.replace('Q:', '').replace('Question:', '').strip()}
            elif line.startswith('A:') or line.startswith('Answer:'):
                if current_card:
                    current_card['back'] = line.replace('A:', '').replace('Answer:', '').strip()
        
        if current_card and 'back' in current_card:
            flashcards.append(current_card)
        
        return flashcards[:10]  # Limit to 10 cards

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    """API endpoint to generate flashcards using AI"""
    try:
        data = request.get_json()
        topic_text = data.get('text', '').strip()
        
        if not topic_text:
            return jsonify({'error': 'No text provided'}), 400
        
        flashcards = FlashcardManager.generate_flashcards_with_ai(topic_text)
        
        if not flashcards:
            return jsonify({'error': 'Failed to generate flashcards. Please try again.'}), 500
        
        return jsonify({'flashcards': flashcards})
        
    except Exception as e:
        logging.error(f"Error in generate_flashcards: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/export-deck/<format>')
def export_deck(format):
    """Export deck in specified format (json or csv)"""
    try:
        deck_data = request.args.get('data')
        if not deck_data:
            return jsonify({'error': 'No deck data provided'}), 400
        
        deck = json.loads(deck_data)
        
        if format.lower() == 'json':
            response = make_response(json.dumps(deck, indent=2))
            response.headers['Content-Type'] = 'application/json'
            response.headers['Content-Disposition'] = f'attachment; filename="{deck.get("name", "deck")}.json"'
            return response
            
        elif format.lower() == 'csv':
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Front', 'Back', 'Subject', 'Difficulty'])
            
            for card in deck.get('cards', []):
                writer.writerow([
                    card.get('front', ''),
                    card.get('back', ''),
                    deck.get('subject', ''),
                    card.get('difficulty', 'medium')
                ])
            
            csv_data = output.getvalue()
            output.close()
            
            response = make_response(csv_data)
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Content-Disposition'] = f'attachment; filename="{deck.get("name", "deck")}.csv"'
            return response
        
        else:
            return jsonify({'error': 'Unsupported format'}), 400
            
    except Exception as e:
        logging.error(f"Error in export_deck: {str(e)}")
        return jsonify({'error': 'Export failed'}), 500

@app.route('/api/calculate-next-review', methods=['POST'])
def calculate_next_review():
    """Calculate next review date for spaced repetition"""
    try:
        data = request.get_json()
        difficulty = data.get('difficulty', 'medium')
        streak = data.get('streak', 0)
        
        next_review = FlashcardManager.calculate_next_review(difficulty, streak)
        return jsonify({'next_review': next_review})
        
    except Exception as e:
        logging.error(f"Error in calculate_next_review: {str(e)}")
        return jsonify({'error': 'Calculation failed'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
