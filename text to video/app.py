import os
import logging
import json
import tempfile
import subprocess
from io import BytesIO
from datetime import datetime
import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from docx import Document
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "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")

# Configuration
UPLOAD_FOLDER = 'uploads'
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'avi', 'mkv'}
ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'ogg', 'm4a'}
ALLOWED_EXTENSIONS = ALLOWED_VIDEO_EXTENSIONS | ALLOWED_AUDIO_EXTENSIONS

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_audio_from_video(video_path):
    """Extract audio from video file"""
    try:
        # Use pydub to extract audio
        audio = AudioSegment.from_file(video_path)
        # Convert to wav for speech recognition
        wav_path = video_path.rsplit('.', 1)[0] + '_audio.wav'
        audio.export(wav_path, format="wav")
        return wav_path
    except Exception as e:
        logging.error(f"Error extracting audio: {str(e)}")
        return None

def transcribe_audio(audio_path, language='en-US'):
    """Transcribe audio file to text with timestamps"""
    try:
        # Initialize recognizer
        r = sr.Recognizer()
        
        # Load audio file
        audio = AudioSegment.from_wav(audio_path)
        
        # Split audio on silence for better transcription
        chunks = split_on_silence(
            audio,
            min_silence_len=1000,  # 1 second
            silence_thresh=audio.dBFS-14,
            keep_silence=500
        )
        
        transcript_data = []
        current_time = 0
        
        for i, chunk in enumerate(chunks):
            # Export chunk to temporary file
            chunk_path = f"temp_chunk_{i}.wav"
            chunk.export(chunk_path, format="wav")
            
            try:
                # Transcribe chunk
                with sr.AudioFile(chunk_path) as source:
                    audio_data = r.record(source)
                    text = r.recognize_google(audio_data, language=language)
                    
                    # Calculate timestamp
                    chunk_duration = len(chunk) / 1000.0  # Convert to seconds
                    
                    transcript_data.append({
                        'start_time': current_time,
                        'end_time': current_time + chunk_duration,
                        'text': text,
                        'speaker': f"Speaker {(i % 2) + 1}"  # Simple speaker alternation
                    })
                    
                    current_time += chunk_duration
                    
            except sr.UnknownValueError:
                logging.warning(f"Could not understand audio in chunk {i}")
                continue
            except sr.RequestError as e:
                logging.error(f"Error with speech recognition service: {e}")
                continue
            finally:
                # Clean up temporary file
                if os.path.exists(chunk_path):
                    os.remove(chunk_path)
        
        return transcript_data
        
    except Exception as e:
        logging.error(f"Error transcribing audio: {str(e)}")
        return []

def format_timestamp(seconds):
    """Format seconds to HH:MM:SS format"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def generate_srt(transcript_data):
    """Generate SRT subtitle format"""
    srt_content = []
    for i, item in enumerate(transcript_data, 1):
        start_time = format_timestamp(item['start_time']).replace(':', ',', 2)
        end_time = format_timestamp(item['end_time']).replace(':', ',', 2)
        
        srt_content.append(f"{i}")
        srt_content.append(f"{start_time} --> {end_time}")
        srt_content.append(item['text'])
        srt_content.append("")
    
    return '\n'.join(srt_content)

def generate_pdf(transcript_data, title="Video Transcript"):
    """Generate PDF from transcript data"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_para = Paragraph(title, styles['Title'])
    story.append(title_para)
    story.append(Spacer(1, 12))
    
    # Transcript content
    for item in transcript_data:
        timestamp = format_timestamp(item['start_time'])
        speaker = item['speaker']
        text = item['text']
        
        # Timestamp and speaker
        header = f"[{timestamp}] {speaker}:"
        header_para = Paragraph(header, styles['Heading2'])
        story.append(header_para)
        
        # Text content
        text_para = Paragraph(text, styles['Normal'])
        story.append(text_para)
        story.append(Spacer(1, 6))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def generate_docx(transcript_data, title="Video Transcript"):
    """Generate DOCX from transcript data"""
    doc = Document()
    doc.add_heading(title, 0)
    
    for item in transcript_data:
        timestamp = format_timestamp(item['start_time'])
        speaker = item['speaker']
        text = item['text']
        
        # Add timestamp and speaker
        p = doc.add_paragraph()
        p.add_run(f"[{timestamp}] {speaker}: ").bold = True
        p.add_run(text)
    
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and transcription"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not supported'}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Extract audio if it's a video file
        file_ext = filename.rsplit('.', 1)[1].lower()
        if file_ext in ALLOWED_VIDEO_EXTENSIONS:
            audio_path = extract_audio_from_video(filepath)
            if not audio_path:
                return jsonify({'error': 'Failed to extract audio from video'}), 500
        else:
            audio_path = filepath
        
        # Get language from request
        language = request.form.get('language', 'en-US')
        
        # Transcribe audio
        transcript_data = transcribe_audio(audio_path, language)
        
        if not transcript_data:
            return jsonify({'error': 'Failed to transcribe audio. Please ensure the audio is clear and in the selected language.'}), 500
        
        # Clean up temporary files
        if audio_path != filepath and os.path.exists(audio_path):
            os.remove(audio_path)
        
        # Generate summary (simple keyword extraction)
        all_text = ' '.join([item['text'] for item in transcript_data])
        words = re.findall(r'\b\w+\b', all_text.lower())
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Only consider words longer than 3 characters
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top keywords
        top_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        keywords = [word for word, count in top_keywords]
        
        # Simple topic suggestion based on keywords
        topic_suggestion = f"This content appears to discuss topics related to: {', '.join(keywords[:5])}"
        
        return jsonify({
            'success': True,
            'transcript': transcript_data,
            'filename': filename,
            'summary': {
                'keywords': keywords,
                'topic_suggestion': topic_suggestion,
                'duration': transcript_data[-1]['end_time'] if transcript_data else 0,
                'word_count': len(all_text.split())
            }
        })
        
    except Exception as e:
        logging.error(f"Upload error: {str(e)}")
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500

@app.route('/download/<format_type>')
def download_transcript(format_type):
    """Download transcript in specified format"""
    try:
        # Get transcript data from request
        transcript_data = request.args.get('data')
        if not transcript_data:
            return jsonify({'error': 'No transcript data provided'}), 400
        
        transcript_data = json.loads(transcript_data)
        filename_base = request.args.get('filename', 'transcript')
        
        if format_type == 'txt':
            # Generate plain text
            content = []
            for item in transcript_data:
                timestamp = format_timestamp(item['start_time'])
                content.append(f"[{timestamp}] {item['speaker']}: {item['text']}")
            
            text_content = '\n\n'.join(content)
            buffer = BytesIO(text_content.encode('utf-8'))
            
            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{filename_base}.txt",
                mimetype='text/plain'
            )
        
        elif format_type == 'srt':
            # Generate SRT
            srt_content = generate_srt(transcript_data)
            buffer = BytesIO(srt_content.encode('utf-8'))
            
            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{filename_base}.srt",
                mimetype='text/plain'
            )
        
        elif format_type == 'pdf':
            # Generate PDF
            pdf_buffer = generate_pdf(transcript_data, filename_base)
            
            return send_file(
                pdf_buffer,
                as_attachment=True,
                download_name=f"{filename_base}.pdf",
                mimetype='application/pdf'
            )
        
        elif format_type == 'docx':
            # Generate DOCX
            docx_buffer = generate_docx(transcript_data, filename_base)
            
            return send_file(
                docx_buffer,
                as_attachment=True,
                download_name=f"{filename_base}.docx",
                mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
        
        else:
            return jsonify({'error': 'Unsupported format'}), 400
            
    except Exception as e:
        logging.error(f"Download error: {str(e)}")
        return jsonify({'error': f'Download failed: {str(e)}'}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
