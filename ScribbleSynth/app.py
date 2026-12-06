import os
import logging
import requests
import json
from flask import Flask, request, jsonify, send_from_directory
from io import StringIO, BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_dev")

# Together AI configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, model="mistralai/Mixtral-8x7B-Instruct-v0.1"):
    """Call Together AI API to generate content"""
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": 2048,
        "temperature": 0.7,
        "top_p": 0.9,
        "repetition_penalty": 1.1
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content'].strip()
        else:
            return "Error: No content generated"
            
    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        return f"Error: Failed to connect to AI service - {str(e)}"
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        return f"Error: Unexpected error occurred - {str(e)}"

def create_prompt(scribble, output_type, tone):
    """Create optimized prompts for different content types and tones"""
    
    tone_instructions = {
        "professional": "professional, clear, and business-appropriate",
        "creative": "creative, imaginative, and engaging",
        "formal": "formal, academic, and sophisticated",
        "emotional": "emotional, heartfelt, and expressive",
        "casual": "casual, friendly, and conversational",
        "humorous": "humorous, witty, and entertaining"
    }
    
    output_instructions = {
        "paragraph": "a well-structured paragraph or short piece",
        "blog": "a complete blog post with introduction, body, and conclusion",
        "story": "a compelling short story with characters, plot, and narrative structure",
        "script": "a screenplay or script format with dialogue and scene descriptions",
        "poem": "a creative poem with rhythm, imagery, and poetic devices",
        "essay": "a structured essay with clear arguments and supporting evidence",
        "email": "a well-formatted email with appropriate subject and body"
    }
    
    tone_desc = tone_instructions.get(tone, "clear and engaging")
    output_desc = output_instructions.get(output_type, "structured content")
    
    if output_type == "script":
        return f"""Transform the following messy input into {output_desc} that is {tone_desc}.

Format as a proper script with:
- Scene headings (INT./EXT. LOCATION - TIME)
- Character names in ALL CAPS
- Dialogue properly formatted
- Action lines in present tense

Input: "{scribble}"

Generate a complete, well-formatted script:"""

    elif output_type == "poem":
        return f"""Transform the following messy input into {output_desc} that is {tone_desc}.

Create a poem with:
- Clear rhythm and flow
- Vivid imagery and metaphors
- Appropriate line breaks and stanzas
- Emotional resonance

Input: "{scribble}"

Generate a beautiful poem:"""

    elif output_type == "blog":
        return f"""Transform the following messy input into {output_desc} that is {tone_desc}.

Structure the blog post with:
- Compelling headline
- Engaging introduction
- Well-organized body paragraphs
- Strong conclusion
- Clear transitions between ideas

Input: "{scribble}"

Generate a complete blog post:"""

    else:
        return f"""Take the following messy input and synthesize it into {output_desc} that is {tone_desc}.

Make it well-structured, coherent, and polished while maintaining the core ideas from the input.

Input: "{scribble}"

Output:"""

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/synthesize', methods=['POST'])
def synthesize():
    try:
        data = request.json
        scribble = data.get('scribble', '').strip()
        output_type = data.get('output_type', 'paragraph')
        tone = data.get('tone', 'professional')
        
        if not scribble:
            return jsonify({'error': 'Please provide some input text to transform'}), 400
        
        if len(scribble) > 5000:
            return jsonify({'error': 'Input text is too long. Please keep it under 5000 characters.'}), 400
        
        # Create optimized prompt
        prompt = create_prompt(scribble, output_type, tone)
        
        # Call Together AI
        result = call_together_ai(prompt)
        
        return jsonify({
            'success': True,
            'result': result,
            'input': scribble,
            'output_type': output_type,
            'tone': tone
        })
        
    except Exception as e:
        logging.error(f"Error in synthesize: {e}")
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

@app.route('/export', methods=['POST'])
def export():
    try:
        data = request.json
        content = data.get('content', '')
        format_type = data.get('format', 'txt')
        title = data.get('title', 'ScribbleSynth Export')
        
        if not content:
            return jsonify({'error': 'No content to export'}), 400
        
        if format_type == 'txt':
            # Create text file
            output = StringIO()
            output.write(f"{title}\n")
            output.write("="*len(title) + "\n\n")
            output.write(content)
            
            # Convert to bytes
            file_content = output.getvalue().encode('utf-8')
            output.close()
            
            return send_file(
                BytesIO(file_content),
                as_attachment=True,
                download_name=f"{title.replace(' ', '_')}.txt",
                mimetype='text/plain'
            )
            
        elif format_type == 'pdf':
            # Create PDF file
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=1*inch)
            
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                spaceAfter=30,
                alignment=1  # Center alignment
            )
            
            story = []
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Split content into paragraphs
            paragraphs = content.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    story.append(Paragraph(para.strip(), styles['Normal']))
                    story.append(Spacer(1, 0.1*inch))
            
            doc.build(story)
            buffer.seek(0)
            
            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{title.replace(' ', '_')}.pdf",
                mimetype='application/pdf'
            )
        
        else:
            return jsonify({'error': 'Unsupported export format'}), 400
            
    except Exception as e:
        logging.error(f"Error in export: {e}")
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
