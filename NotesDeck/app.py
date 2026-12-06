import os
import logging
import json
import zipfile
import tempfile
from datetime import datetime
from io import BytesIO
import speech_recognition as sr
from flask import Flask, render_template_string, request, jsonify, send_file, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix
import together
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import markdown

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "notesdeck-secret-key-2024")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Initialize Together AI client
together_api_key = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
together_client = together.Together(api_key=together_api_key)

# Initialize speech recognition
recognizer = sr.Recognizer()

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/ai/summarize', methods=['POST'])
def ai_summarize():
    try:
        data = request.get_json()
        content = data.get('content', '')
        
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        # Use Together AI for summarization
        response = together_client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that creates concise bullet-point summaries of text content. Keep summaries clear and actionable."
                },
                {
                    "role": "user",
                    "content": f"Please summarize the following text into bullet points:\n\n{content}"
                }
            ],
            max_tokens=300,
            temperature=0.3
        )
        
        summary = response.choices[0].message.content
        return jsonify({'summary': summary})
        
    except Exception as e:
        logging.error(f"Error in AI summarization: {str(e)}")
        return jsonify({'error': f'Failed to generate summary: {str(e)}'}), 500

@app.route('/api/ai/suggest-title', methods=['POST'])
def ai_suggest_title():
    try:
        data = request.get_json()
        content = data.get('content', '')
        
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        # Use Together AI for title suggestion
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-2-7b-chat-hf",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that suggests concise, descriptive titles for notes based on their content. Provide 3 different title options."
                },
                {
                    "role": "user",
                    "content": f"Please suggest 3 concise titles for a note with this content:\n\n{content[:500]}..."
                }
            ],
            max_tokens=100,
            temperature=0.5
        )
        
        suggestions = response.choices[0].message.content
        # Parse suggestions into a list
        title_list = [title.strip() for title in suggestions.split('\n') if title.strip()]
        
        return jsonify({'suggestions': title_list[:3]})
        
    except Exception as e:
        logging.error(f"Error in AI title suggestion: {str(e)}")
        return jsonify({'error': f'Failed to suggest titles: {str(e)}'}), 500

@app.route('/api/ai/translate', methods=['POST'])
def ai_translate():
    try:
        data = request.get_json()
        content = data.get('content', '')
        target_language = data.get('target_language', 'Spanish')
        
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        # Use Together AI for translation
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-2-7b-chat-hf",
            messages=[
                {
                    "role": "system",
                    "content": f"You are a professional translator. Translate the given text to {target_language} while maintaining the original meaning and tone."
                },
                {
                    "role": "user",
                    "content": f"Please translate this text to {target_language}:\n\n{content}"
                }
            ],
            max_tokens=1000,
            temperature=0.2
        )
        
        translation = response.choices[0].message.content
        return jsonify({'translation': translation})
        
    except Exception as e:
        logging.error(f"Error in AI translation: {str(e)}")
        return jsonify({'error': f'Failed to translate: {str(e)}'}), 500

@app.route('/api/ai/enhance', methods=['POST'])
def ai_enhance():
    try:
        data = request.get_json()
        content = data.get('content', '')
        
        if not content:
            return jsonify({'error': 'No content provided'}), 400
        
        # Use Together AI for text enhancement
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-2-7b-chat-hf",
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional editor. Improve the grammar, clarity, and tone of the given text while maintaining its original meaning and intent."
                },
                {
                    "role": "user",
                    "content": f"Please improve the grammar, clarity, and tone of this text:\n\n{content}"
                }
            ],
            max_tokens=1000,
            temperature=0.3
        )
        
        enhanced_text = response.choices[0].message.content
        return jsonify({'enhanced_text': enhanced_text})
        
    except Exception as e:
        logging.error(f"Error in AI enhancement: {str(e)}")
        return jsonify({'error': f'Failed to enhance text: {str(e)}'}), 500

@app.route('/api/ai/ask-question', methods=['POST'])
def ai_ask_question():
    try:
        data = request.get_json()
        content = data.get('content', '')
        question = data.get('question', '')
        
        if not content or not question:
            return jsonify({'error': 'Content and question are required'}), 400
        
        # Use Together AI to answer questions about the note
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-2-7b-chat-hf",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that answers questions about provided text content. Be concise and accurate."
                },
                {
                    "role": "user",
                    "content": f"Based on this note content:\n\n{content}\n\nQuestion: {question}"
                }
            ],
            max_tokens=300,
            temperature=0.3
        )
        
        answer = response.choices[0].message.content
        return jsonify({'answer': answer})
        
    except Exception as e:
        logging.error(f"Error in AI question answering: {str(e)}")
        return jsonify({'error': f'Failed to answer question: {str(e)}'}), 500

@app.route('/api/voice-to-text', methods=['POST'])
def voice_to_text():
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        
        # Save uploaded audio to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
            audio_file.save(temp_audio.name)
            
            # Use speech recognition
            with sr.AudioFile(temp_audio.name) as source:
                audio = recognizer.record(source)
                text = recognizer.recognize_google(audio)
                
            # Clean up temporary file
            os.unlink(temp_audio.name)
            
            return jsonify({'text': text})
        
    except sr.UnknownValueError:
        return jsonify({'error': 'Could not understand audio'}), 400
    except sr.RequestError as e:
        return jsonify({'error': f'Speech recognition service error: {str(e)}'}), 500
    except Exception as e:
        logging.error(f"Error in voice-to-text: {str(e)}")
        return jsonify({'error': f'Failed to convert voice to text: {str(e)}'}), 500

@app.route('/api/export/pdf', methods=['POST'])
def export_pdf():
    try:
        data = request.get_json()
        notes = data.get('notes', [])
        
        if not notes:
            return jsonify({'error': 'No notes provided'}), 400
        
        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        for note in notes:
            # Add title
            title = Paragraph(f"<b>{note.get('title', 'Untitled')}</b>", styles['Title'])
            story.append(title)
            story.append(Spacer(1, 12))
            
            # Add content
            content = note.get('content', '').replace('\n', '<br/>')
            content_para = Paragraph(content, styles['Normal'])
            story.append(content_para)
            story.append(Spacer(1, 24))
        
        doc.build(story)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'notesdeck_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf',
            mimetype='application/pdf'
        )
        
    except Exception as e:
        logging.error(f"Error in PDF export: {str(e)}")
        return jsonify({'error': f'Failed to export PDF: {str(e)}'}), 500

@app.route('/api/export/zip', methods=['POST'])
def export_zip():
    try:
        data = request.get_json()
        notes = data.get('notes', [])
        
        if not notes:
            return jsonify({'error': 'No notes provided'}), 400
        
        # Create ZIP in memory
        buffer = BytesIO()
        
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for i, note in enumerate(notes):
                title = note.get('title', f'note_{i+1}')
                content = note.get('content', '')
                
                # Sanitize filename
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                filename = f"{safe_title}.md"
                
                # Add markdown content
                markdown_content = f"# {title}\n\n{content}"
                zip_file.writestr(filename, markdown_content.encode('utf-8'))
        
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'notesdeck_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.zip',
            mimetype='application/zip'
        )
        
    except Exception as e:
        logging.error(f"Error in ZIP export: {str(e)}")
        return jsonify({'error': f'Failed to export ZIP: {str(e)}'}), 500

@app.route('/api/export/markdown', methods=['POST'])
def export_markdown():
    try:
        data = request.get_json()
        note = data.get('note', {})
        
        if not note:
            return jsonify({'error': 'No note provided'}), 400
        
        title = note.get('title', 'Untitled')
        content = note.get('content', '')
        
        # Create markdown content
        markdown_content = f"# {title}\n\n{content}"
        
        # Create file in memory
        buffer = BytesIO()
        buffer.write(markdown_content.encode('utf-8'))
        buffer.seek(0)
        
        # Sanitize filename
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"{safe_title}.md",
            mimetype='text/markdown'
        )
        
    except Exception as e:
        logging.error(f"Error in Markdown export: {str(e)}")
        return jsonify({'error': f'Failed to export Markdown: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
