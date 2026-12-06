import os
import logging
from flask import Flask, render_template, request, jsonify
from ai_service import MotivationAI

# Configure logging for debugging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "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")

# Initialize AI service
motivation_ai = MotivationAI()

@app.route('/')
def index():
    """Main page route"""
    return render_template('index.html')

@app.route('/api/quote/random')
def get_random_quote():
    """Get a random motivational quote"""
    try:
        category = request.args.get('category', 'general')
        quote_data = motivation_ai.generate_quote(category)
        return jsonify(quote_data)
    except Exception as e:
        logging.error(f"Error generating quote: {e}")
        return jsonify({"error": "Failed to generate quote"}), 500

@app.route('/api/quote/daily')
def get_daily_quote():
    """Get the daily motivational quote"""
    try:
        daily_quote = motivation_ai.get_daily_quote()
        return jsonify(daily_quote)
    except Exception as e:
        logging.error(f"Error getting daily quote: {e}")
        return jsonify({"error": "Failed to get daily quote"}), 500

@app.route('/api/chat', methods=['POST'])
def chat_with_ai():
    """Chat with AI motivation coach"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        mood = data.get('mood', 'neutral')
        
        response = motivation_ai.chat_response(message, mood)
        return jsonify(response)
    except Exception as e:
        logging.error(f"Error in AI chat: {e}")
        return jsonify({"error": "Failed to get AI response"}), 500

@app.route('/api/content/recommend', methods=['POST'])
def recommend_content():
    """Get personalized content recommendations"""
    try:
        data = request.get_json()
        preferences = data.get('preferences', {})
        mood = data.get('mood', 'neutral')
        
        recommendations = motivation_ai.recommend_content(preferences, mood)
        return jsonify(recommendations)
    except Exception as e:
        logging.error(f"Error getting recommendations: {e}")
        return jsonify({"error": "Failed to get recommendations"}), 500

@app.route('/api/wallpaper/generate', methods=['POST'])
def generate_wallpaper():
    """Generate motivational wallpaper"""
    try:
        data = request.get_json()
        quote = data.get('quote', '')
        style = data.get('style', 'minimal')
        
        wallpaper_data = motivation_ai.generate_wallpaper(quote, style)
        return jsonify(wallpaper_data)
    except Exception as e:
        logging.error(f"Error generating wallpaper: {e}")
        return jsonify({"error": "Failed to generate wallpaper"}), 500

@app.route('/api/moderate/content', methods=['POST'])
def moderate_content():
    """Moderate user-submitted content"""
    try:
        data = request.get_json()
        content = data.get('content', '')
        
        moderation_result = motivation_ai.moderate_content(content)
        return jsonify(moderation_result)
    except Exception as e:
        logging.error(f"Error moderating content: {e}")
        return jsonify({"error": "Failed to moderate content"}), 500

if __name__ == '__main__':
    # Run the app on port 5000 for external accessibility
    app.run(host='0.0.0.0', port=5000, debug=True)
