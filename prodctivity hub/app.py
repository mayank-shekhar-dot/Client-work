import os
from flask import Flask, render_template_string
from flask import Flask, render_template, request, jsonify, redirect, url_for
from datetime import datetime
import json
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
# Daily motivational quotes
QUOTES = [
    {"text": "The way to get started is to quit talking and begin doing.", "author": "Walt Disney"},
    {"text": "Innovation distinguishes between a leader and a follower.", "author": "Steve Jobs"},
    {"text": "Your time is limited, don't waste it living someone else's life.", "author": "Steve Jobs"},
    {"text": "Life is what happens to you while you're busy making other plans.", "author": "John Lennon"},
    {"text": "The future belongs to those who believe in the beauty of their dreams.", "author": "Eleanor Roosevelt"},
    {"text": "It is during our darkest moments that we must focus to see the light.", "author": "Aristotle"},
    {"text": "Success is not final, failure is not fatal: it is the courage to continue that counts.", "author": "Winston Churchill"},
    {"text": "The only impossible journey is the one you never begin.", "author": "Tony Robbins"},
    {"text": "In the middle of difficulty lies opportunity.", "author": "Albert Einstein"},
    {"text": "Believe you can and you're halfway there.", "author": "Theodore Roosevelt"}
]

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/quote')

def get_daily_quote():
    # Get a quote based on the day of year to ensure it changes daily
    day_of_year = datetime.now().timetuple().tm_yday
    quote = QUOTES[day_of_year % len(QUOTES)]
    return jsonify(quote)
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)