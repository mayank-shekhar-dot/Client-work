import os
import logging
from flask import Flask, render_template, request, jsonify
import speech_recognition as sr
import pyttsx3
import tempfile
import wave
import io
import base64
from together import Together
import threading
import time

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "voicemorpher_secret_key_2025")

# Initialize Together AI client
together_client = Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# Initialize speech recognition
recognizer = sr.Recognizer()

# ✅ Fixed VOICE_MODES (only valid version retained)
VOICE_MODES = {
    "professional": """Transform the following text to sound more professional, formal, and business-appropriate. Use clear, concise language with proper grammar and professional vocabulary. Maintain the core message but elevate the tone:

Text: {text}

Professional version:""",
    
    "friendly": """Transform the following text to sound more friendly, warm, and conversational. Use a casual, approachable tone with enthusiasm and personal connection. Make it sound like talking to a close friend:

Text: {text}

Friendly version:""",
    
    "dramatic": """Transform the following text to be more dramatic, theatrical, and emotionally intense. Use vivid language, strong emotions, and dramatic flair. Make it sound like a movie script or theatrical performance:

Text: {text}

Dramatic version:""",
    
    "robotic": """Transform the following text to sound robotic, mechanical, and systematic. Use technical language, precise terminology, and structured sentences. Make it sound like an AI or robot speaking:

Text: {text}

Robotic version:""",
    
    "whisper": """Transform the following text to convey secrecy, intimacy, and mystery. Use softer language, create suspense, and make it sound like sharing a secret or confidential information:

Text: {text}

Whispered version:"""
}

def transcribe_audio(audio_file_path):
    try:
        with sr.AudioFile(audio_file_path) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.record(source)
        text = recognizer.recognize_google(audio)
        return {"success": True, "text": text}
    except sr.UnknownValueError:
        return {"success": False, "error": "Could not understand the audio"}
    except sr.RequestError as e:
        return {"success": False, "error": f"Speech recognition service error: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": f"Transcription error: {str(e)}"}

def transform_text_with_ai(text, mode):
    try:
        if mode not in VOICE_MODES:
            return {"success": False, "error": "Invalid voice mode"}
        
        prompt = VOICE_MODES[mode].format(text=text)
        
        response = together_client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7
        )
        
        transformed_text = response.choices[0].message.content.strip()
        return {"success": True, "text": transformed_text}
    except Exception as e:
        logging.error(f"AI transformation error: {str(e)}")
        return {"success": False, "error": f"AI transformation failed: {str(e)}"}

def generate_tts_audio(text):
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        if voices:
            engine.setProperty('voice', voices[0].id)
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 0.9)
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            temp_path = tmp_file.name
        
        engine.save_to_file(text, temp_path)
        engine.runAndWait()
        
        with open(temp_path, 'rb') as audio_file:
            audio_data = audio_file.read()
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        os.unlink(temp_path)
        return {"success": True, "audio_base64": audio_base64}
    except Exception as e:
        logging.error(f"TTS generation error: {str(e)}")
        return {"success": False, "error": f"Text-to-speech generation failed: {str(e)}"}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/transcribe', methods=['POST'])
def api_transcribe():
    try:
        if 'audio' not in request.files:
            return jsonify({"success": False, "error": "No audio file provided"})
        
        audio_file = request.files['audio']
        if audio_file.filename == '':
            return jsonify({"success": False, "error": "Empty audio file"})
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            audio_file.save(tmp_file.name)
            temp_path = tmp_file.name
        
        try:
            with wave.open(temp_path, 'rb') as wav_file:
                if wav_file.getnframes() == 0:
                    os.unlink(temp_path)
                    return jsonify({"success": False, "error": "Invalid or empty audio file"})
        except wave.Error:
            pass
        
        result = transcribe_audio(temp_path)
        os.unlink(temp_path)
        return jsonify(result)
    except Exception as e:
        logging.error(f"Transcription API error: {str(e)}")
        return jsonify({"success": False, "error": f"Server error: {str(e)}"})

@app.route('/api/transform', methods=['POST'])
def api_transform():
    try:
        data = request.get_json()
        if not data or 'text' not in data or 'mode' not in data:
            return jsonify({"success": False, "error": "Missing text or mode parameter"})
        
        text = data['text']
        mode = data['mode']
        
        if not text.strip():
            return jsonify({"success": False, "error": "Empty text provided"})
        
        result = transform_text_with_ai(text, mode)
        return jsonify(result)
    except Exception as e:
        logging.error(f"Transform API error: {str(e)}")
        return jsonify({"success": False, "error": f"Server error: {str(e)}"})

@app.route('/api/generate-speech', methods=['POST'])
def api_generate_speech():
    try:
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({"success": False, "error": "Missing text parameter"})
        
        text = data['text']
        if not text.strip():
            return jsonify({"success": False, "error": "Empty text provided"})
        
        result = generate_tts_audio(text)
        return jsonify(result)
    except Exception as e:
        logging.error(f"TTS API error: {str(e)}")
        return jsonify({"success": False, "error": f"Server error: {str(e)}"})

@app.route('/api/record-audio', methods=['POST'])
def api_record_audio():
    try:
        data = request.get_json()
        if not data or 'audio_data' not in data:
            return jsonify({"success": False, "error": "Missing audio data"})
        
        audio_data = base64.b64decode(data['audio_data'])
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            tmp_file.write(audio_data)
            temp_path = tmp_file.name
        
        result = transcribe_audio(temp_path)
        os.unlink(temp_path)
        return jsonify(result)
    except Exception as e:
        logging.error(f"Record audio API error: {str(e)}")
        return jsonify({"success": False, "error": f"Server error: {str(e)}"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
