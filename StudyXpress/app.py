import os
import json
import requests
import trafilatura
from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from io import BytesIO
import re
from urllib.parse import urlparse, parse_qs
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "study-xpress-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_message="You are a helpful educational AI assistant."):
    """Make API call to Together AI"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 1000,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        logging.error(f"Together AI API error: {e}")
        return f"Error: Unable to process request. Please check your API key and try again."

def extract_youtube_video_id(url):
    """Extract YouTube video ID from URL"""
    parsed_url = urlparse(url)
    if parsed_url.hostname in ['www.youtube.com', 'youtube.com']:
        if parsed_url.path == '/watch':
            return parse_qs(parsed_url.query).get('v', [None])[0]
        elif parsed_url.path.startswith('/embed/'):
            return parsed_url.path.split('/')[2]
    elif parsed_url.hostname in ['youtu.be']:
        return parsed_url.path[1:]
    return None

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/study-buddy', methods=['POST'])
def study_buddy():
    """AI Study Buddy for real-time Q&A"""
    data = request.get_json()
    question = data.get('question', '')
    
    if not question:
        return jsonify({'error': 'Question is required'}), 400
    
    system_message = """You are StudyXpress AI Study Buddy. You help students understand concepts clearly and simply. 
    Provide helpful, educational responses that are easy to understand. Break down complex topics into simple explanations.
    Always be encouraging and supportive in your responses."""
    
    prompt = f"Student question: {question}\n\nPlease provide a clear, helpful explanation that a student can easily understand."
    
    response = call_together_ai(prompt, system_message)
    return jsonify({'response': response})

@app.route('/api/generate-notes', methods=['POST'])
def generate_notes():
    """Generate instant topic notes"""
    data = request.get_json()
    topic = data.get('topic', '')
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    system_message = """You are an expert note-taking AI for StudyXpress. Create comprehensive, well-structured study notes 
    that are easy to understand and remember. Use bullet points, headers, and clear explanations."""
    
    prompt = f"""Create detailed study notes for the topic: "{topic}"

    Please structure the notes with:
    - Main concepts and definitions
    - Key points with explanations
    - Important facts to remember
    - Examples where applicable
    
    Make the notes comprehensive yet easy to study from."""
    
    response = call_together_ai(prompt, system_message)
    return jsonify({'notes': response})

@app.route('/api/create-quiz', methods=['POST'])
def create_quiz():
    """Smart Quiz Builder - create MCQs with explanations"""
    data = request.get_json()
    topic = data.get('topic', '')
    num_questions = int(data.get('num_questions', 5))
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    system_message = """You are a quiz creation expert for StudyXpress. Create engaging multiple-choice questions 
    with clear explanations for educational purposes. Each question should test understanding of key concepts."""
    
    prompt = f"""Create {num_questions} multiple-choice questions about: "{topic}"

    For each question, provide:
    1. The question
    2. Four answer options (A, B, C, D)
    3. The correct answer
    4. A brief explanation of why that answer is correct
    
    Format each question clearly and make sure they test different aspects of the topic.
    Return the response in a structured format that's easy to parse."""
    
    response = call_together_ai(prompt, system_message)
    return jsonify({'quiz': response})

@app.route('/api/summarize-url', methods=['POST'])
def summarize_url():
    """Web Snippet Summarizer - summarize article URLs"""
    data = request.get_json()
    url = data.get('url', '')
    
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    try:
        # Extract text content from the URL
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return jsonify({'error': 'Unable to fetch content from URL'}), 400
            
        text_content = trafilatura.extract(downloaded)
        if not text_content:
            return jsonify({'error': 'No readable content found at URL'}), 400
        
        # Limit content length for API call
        max_content_length = 3000
        if len(text_content) > max_content_length:
            text_content = text_content[:max_content_length] + "..."
        
        system_message = """You are a content summarizer for StudyXpress. Create concise, educational summaries 
        that help students understand the key points from articles and web content."""
        
        prompt = f"""Please create a study-ready summary of this web content:

        {text_content}

        Focus on:
        - Main ideas and key concepts
        - Important facts and data
        - Educational takeaways
        - Any conclusions or insights
        
        Make it concise but comprehensive for study purposes."""
        
        response = call_together_ai(prompt, system_message)
        return jsonify({'summary': response, 'url': url})
        
    except Exception as e:
        logging.error(f"URL summarization error: {e}")
        return jsonify({'error': 'Failed to process URL'}), 500

@app.route('/api/explain-youtube', methods=['POST'])
def explain_youtube():
    """YouTube Video Explainer - explain educational content from YouTube links"""
    data = request.get_json()
    url = data.get('url', '')
    
    if not url:
        return jsonify({'error': 'YouTube URL is required'}), 400
    
    video_id = extract_youtube_video_id(url)
    if not video_id:
        return jsonify({'error': 'Invalid YouTube URL'}), 400
    
    # For now, we'll provide a general explanation about video analysis
    # In a production environment, you'd integrate with YouTube API to get transcript/metadata
    system_message = """You are an educational content analyzer for StudyXpress. Help students understand 
    educational videos by providing study guidance and key learning points."""
    
    prompt = f"""A student has shared a YouTube video link: {url}

    Since I cannot directly access the video content, please provide:
    1. General guidance on how to effectively study from educational videos
    2. Tips for taking notes while watching
    3. Suggestions for identifying key concepts
    4. How to create study materials from video content
    
    Make this helpful and actionable for students."""
    
    response = call_together_ai(prompt, system_message)
    return jsonify({'explanation': response, 'video_id': video_id})

@app.route('/api/export-pdf', methods=['POST'])
def export_pdf():
    """Export notes or quiz as PDF"""
    data = request.get_json()
    content = data.get('content', '')
    title = data.get('title', 'StudyXpress Export')
    content_type = data.get('type', 'notes')
    
    if not content:
        return jsonify({'error': 'Content is required'}), 400
    
    try:
        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Create custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            textColor='darkblue'
        )
        
        content_style = ParagraphStyle(
            'CustomContent',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=12,
            leftIndent=0,
            rightIndent=0
        )
        
        # Build PDF content
        story = []
        
        # Add title
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 20))
        
        # Add content
        # Split content into paragraphs and format
        paragraphs = content.split('\n')
        for para in paragraphs:
            if para.strip():
                # Clean the text for PDF
                clean_para = para.replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(clean_para, content_style))
                story.append(Spacer(1, 6))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'{title.replace(" ", "_")}.pdf',
            mimetype='application/pdf'
        )
        
    except Exception as e:
        logging.error(f"PDF export error: {e}")
        return jsonify({'error': 'Failed to generate PDF'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
