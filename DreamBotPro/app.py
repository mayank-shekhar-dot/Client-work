import os
import logging
from flask import Flask, render_template, request, jsonify, send_file
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import io
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dreambot-dev-secret")
CORS(app)

# Together AI configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_BASE_URL = "https://api.together.xyz/v1/chat/completions"

TOGETHER_MODELS = {
    "text": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
    "chat": "mistralai/Mixtral-8x7B-Instruct-v0.1"
}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_response():
    """Generate AI response using Together AI"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        prompt = data.get('prompt', '').strip()
        task_type = data.get('task_type', 'text').lower()
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
            
        if task_type not in TOGETHER_MODELS:
            return jsonify({"error": "Invalid task type"}), 400
            
        # Prepare the request to Together AI
        model = TOGETHER_MODELS[task_type]
        
        # Format the prompt based on task type
        if task_type == "code":
            system_msg = "You are a helpful coding assistant. Provide clean, well-commented code solutions."
        elif task_type == "chat":
            system_msg = "You are a friendly and helpful AI assistant. Engage in natural conversation."
        else:  # text
            system_msg = "You are a helpful AI assistant. Provide clear, informative responses."
            
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": False
        }
        
        logging.debug(f"Sending request to Together AI with model: {model}")
        
        response = requests.post(TOGETHER_BASE_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get('choices', [{}])[0].get('message', {}).get('content', '')
            
            if not ai_response:
                return jsonify({"error": "Empty response from AI model"}), 500
                
            return jsonify({
                "response": ai_response,
                "model": model,
                "task_type": task_type
            })
        else:
            error_msg = f"Together AI API error: {response.status_code}"
            try:
                error_detail = response.json().get('error', {}).get('message', '')
                if error_detail:
                    error_msg += f" - {error_detail}"
            except:
                pass
            logging.error(error_msg)
            return jsonify({"error": error_msg}), 500
            
    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timeout. Please try again."}), 500
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Connection error. Please check your internet connection."}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

@app.route('/api/export-pdf', methods=['POST'])
def export_pdf():
    """Export response as PDF"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        prompt = data.get('prompt', '')
        response_text = data.get('response', '')
        task_type = data.get('task_type', 'text')
        
        if not response_text:
            return jsonify({"error": "No response to export"}), 400
        
        # Create PDF in memory
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=1*inch)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = styles['Title']
        title_style.fontSize = 18
        story.append(Paragraph("DreamBotPro - AI Response", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Task type
        story.append(Paragraph(f"<b>Task Type:</b> {task_type.title()}", styles['Normal']))
        story.append(Spacer(1, 0.1*inch))
        
        # Prompt
        if prompt:
            story.append(Paragraph("<b>Prompt:</b>", styles['Heading2']))
            story.append(Paragraph(prompt, styles['Normal']))
            story.append(Spacer(1, 0.2*inch))
        
        # Response
        story.append(Paragraph("<b>AI Response:</b>", styles['Heading2']))
        
        # Handle code formatting
        if task_type == 'code':
            # Split response into lines and handle code blocks
            lines = response_text.split('\n')
            for line in lines:
                if line.strip():
                    story.append(Paragraph(line, styles['Code']))
                else:
                    story.append(Spacer(1, 0.1*inch))
        else:
            # Regular text formatting
            paragraphs = response_text.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    story.append(Paragraph(para, styles['Normal']))
                    story.append(Spacer(1, 0.1*inch))
        
        doc.build(story)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"dreambot_response_{task_type}.pdf",
            mimetype='application/pdf'
        )
        
    except Exception as e:
        logging.error(f"PDF export error: {str(e)}")
        return jsonify({"error": "Failed to generate PDF"}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
