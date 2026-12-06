import os
import logging
import json
import base64
import io
from datetime import datetime
from urllib.parse import urlparse, parse_qs
import re

from flask import Flask, render_template, request, jsonify, redirect, url_for
import google.generativeai as genai
import PyPDF2
from youtube_transcript_api import YouTubeTranscriptApi
import requests
from PIL import Image
import pytesseract

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "AIzaSyAC9pIk15FtKK-ajkue6NfZhyxMyNt6R34")

# Configure Google Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyAC9pIk15FtKK-ajkue6NfZhyxMyNt6R34")
genai.configure(api_key=GEMINI_API_KEY)

class NotesGenerator:
    def __init__(self):
        self.model = genai.GenerativeModel('models/gemini-1.5-pro')
        self.vision_model = genai.GenerativeModel('models/gemini-1.0-pro-vision')

    def generate_notes(self, content, content_type="text", additional_features=None):
        try:
            if additional_features is None:
                additional_features = []
            prompt = self._create_prompt(content, content_type, additional_features)
            response = self.model.generate_content(prompt)
            structured_notes = self._parse_response(response.text)
            return {
                "success": True,
                "notes": structured_notes,
                "generated_at": datetime.now().isoformat()
            }
        except Exception as e:
            logging.error(f"Error generating notes: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to generate notes: {str(e)}"
            }

    def _create_prompt(self, content, content_type, features):
        base_prompt = f"""
        You are an expert AI tutor helping students create comprehensive study notes. 

        Content Type: {content_type}
        Content: {content}

        Please generate well-structured notes with the following components:

        1. **TITLE**: Generate an appropriate title based on the main topic
        2. **TOPIC DETECTION**: Identify the main subject/field (e.g., Mathematics, History, Science, etc.)
        3. **SUMMARY**: Provide a concise bullet-point summary (3-5 main points)
        4. **KEY POINTS**: Extract important information including:
           - Definitions and concepts
           - Important dates and events
           - Formulas and equations
           - Names and places
           - Critical facts
        5. **SIMPLIFIED EXPLANATION**: Explain complex concepts in simple terms (ELI5 style)
        6. **CATEGORIZATION**: Suggest appropriate subject category and subtopics
        """

        if "quiz" in features:
            base_prompt += "\n7. **QUIZ QUESTIONS**: Generate 5 multiple choice questions and 3 short answer questions based on the content"
        if "flashcards" in features:
            base_prompt += "\n8. **FLASHCARDS**: Create 10 question-answer pairs for flashcard study"
        if "highlights" in features:
            base_prompt += "\n9. **IMPORTANT HIGHLIGHTS**: Identify the most crucial sentences/phrases that should be highlighted"

        base_prompt += """
        
        Format your response as JSON with the following structure:
        {
            "title": "Generated Title",
            "subject": "Subject Category",
            "summary": ["point1", "point2", "point3"],
            "key_points": {
                "definitions": ["def1", "def2"],
                "dates": ["date1", "date2"],
                "formulas": ["formula1", "formula2"],
                "important_facts": ["fact1", "fact2"]
            },
            "simplified_explanation": "ELI5 explanation here",
            "subtopics": ["subtopic1", "subtopic2"],
            "quiz_questions": [...],
            "flashcards": [...],
            "highlights": [...]
        }
        """
        return base_prompt

    def _parse_response(self, response_text):
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start != -1 and json_end != -1:
                json_str = response_text[json_start:json_end]
                return json.loads(json_str)
            else:
                return {
                    "title": "Generated Notes",
                    "subject": "General",
                    "summary": ["AI-generated summary available"],
                    "content": response_text,
                    "key_points": {
                        "definitions": [],
                        "dates": [],
                        "formulas": [],
                        "important_facts": []
                    },
                    "simplified_explanation": response_text[:500] + "...",
                    "subtopics": []
                }
        except json.JSONDecodeError:
            return {
                "title": "Generated Notes",
                "subject": "General",
                "content": response_text,
                "summary": ["Content processed successfully"],
                "key_points": {
                    "definitions": [],
                    "dates": [],
                    "formulas": [],
                    "important_facts": []
                },
                "simplified_explanation": "Content has been processed",
                "subtopics": []
            }

    def process_image_ocr(self, image_data):
        try:
            image_bytes = base64.b64decode(image_data.split(',')[1])
            image = Image.open(io.BytesIO(image_bytes))
            text = pytesseract.image_to_string(image)
            return {
                "success": True,
                "text": text,
                "message": "Text extracted successfully from image"
            }
        except Exception as e:
            logging.error(f"OCR Error: {str(e)}")
            return {
                "success": False,
                "error": f"OCR processing failed: {str(e)}"
            }

notes_gen = NotesGenerator()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/generate-notes', methods=['POST'])
def generate_notes():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
        input_type = data.get('type', 'text')
        content = data.get('content', '')
        features = data.get('features', [])
        if not content:
            return jsonify({"success": False, "error": "No content provided"}), 400
        result = notes_gen.generate_notes(content, input_type, features)
        return jsonify(result)
    except Exception as e:
        logging.error(f"Error in generate_notes: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/process-pdf', methods=['POST'])
def process_pdf():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({"success": False, "error": "File must be a PDF"}), 400
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        if not text.strip():
            return jsonify({"success": False, "error": "No text found in PDF"}), 400
        return jsonify({
            "success": True,
            "text": text,
            "pages": len(pdf_reader.pages)
        })
    except Exception as e:
        logging.error(f"Error processing PDF: {str(e)}")
        return jsonify({"success": False, "error": f"PDF processing failed: {str(e)}"}), 500

@app.route('/api/process-youtube', methods=['POST'])
def process_youtube():
    try:
        data = request.get_json()
        url = data.get('url', '')
        if not url:
            return jsonify({"success": False, "error": "No URL provided"}), 400
        video_id = extract_youtube_id(url)
        if not video_id:
            return jsonify({"success": False, "error": "Invalid YouTube URL"}), 400
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
            transcript_text = " ".join([entry['text'] for entry in transcript_list])
            return jsonify({
                "success": True,
                "text": transcript_text,
                "video_id": video_id
            })
        except Exception as transcript_error:
            return jsonify({
                "success": False,
                "error": f"Could not retrieve transcript: {str(transcript_error)}"
            }), 400
    except Exception as e:
        logging.error(f"Error processing YouTube: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/process-image', methods=['POST'])
def process_image():
    try:
        data = request.get_json()
        image_data = data.get('image', '')
        if not image_data:
            return jsonify({"success": False, "error": "No image data provided"}), 400
        result = notes_gen.process_image_ocr(image_data)
        return jsonify(result)
    except Exception as e:
        logging.error(f"Error processing image: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/chat-with-notes', methods=['POST'])
def chat_with_notes():
    try:
        data = request.get_json()
        question = data.get('question', '')
        notes_context = data.get('notes', '')
        if not question:
            return jsonify({"success": False, "error": "No question provided"}), 400
        if not notes_context:
            return jsonify({"success": False, "error": "No notes context provided"}), 400
        prompt = f"""
        Based on the following notes, please answer the user's question:

        Notes: {notes_context}

        Question: {question}

        Please provide a clear, helpful answer based only on the information in the notes.
        If the notes don't contain enough information to answer the question, please say so.
        """
        response = notes_gen.model.generate_content(prompt)
        return jsonify({
            "success": True,
            "answer": response.text
        })
    except Exception as e:
        logging.error(f"Error in chat: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

def extract_youtube_id(url):
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
