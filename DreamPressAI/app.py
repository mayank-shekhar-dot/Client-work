import os
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
from together import Together
import json
import io
from datetime import datetime
import re
import zipfile
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Initialize Together API client
together_client = Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# AI Models configuration
MODELS = {
    "writing": "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "code": "meta-llama/Llama-3-8b-chat-hf",
    "keywords": "togethercomputer/llama-2-7b-chat"
}

# Writing templates
WRITING_TEMPLATES = {
    "blog_post": {
        "name": "Blog Post",
        "structure": "# [Title]\n\n## Introduction\n[Hook and brief overview]\n\n## Main Content\n[Key points and details]\n\n## Conclusion\n[Summary and call to action]",
        "prompts": ["Write an engaging blog post about", "Create a comprehensive guide on", "Share insights about"]
    },
    "press_release": {
        "name": "Press Release",
        "structure": "# [HEADLINE]\n\n**[City, Date]** - [Opening paragraph with key announcement]\n\n[Body paragraphs with details]\n\n### About [Company]\n[Company description]\n\n### Contact Information\n[Contact details]",
        "prompts": ["Announce", "Launch", "Introduce"]
    },
    "product_description": {
        "name": "Product Description",
        "structure": "# [Product Name]\n\n## Key Features\n- [Feature 1]\n- [Feature 2]\n- [Feature 3]\n\n## Benefits\n[How it helps customers]\n\n## Specifications\n[Technical details]\n\n## Call to Action\n[Purchase or learn more]",
        "prompts": ["Describe", "Showcase", "Present"]
    },
    "linkedin_article": {
        "name": "LinkedIn Article",
        "structure": "# [Professional Title]\n\n[Personal anecdote or industry insight]\n\n## Key Takeaways\n1. [Point 1]\n2. [Point 2]\n3. [Point 3]\n\n## Conclusion\n[Professional insight and engagement question]\n\n#hashtags #relevant #to #topic",
        "prompts": ["Share professional insights about", "Discuss industry trends in", "Reflect on"]
    },
    "newsletter": {
        "name": "Newsletter",
        "structure": "# [Newsletter Title - Issue #]\n\n## This Week's Highlights\n[Key updates and news]\n\n## Featured Content\n[Main article or story]\n\n## Quick Updates\n- [Update 1]\n- [Update 2]\n- [Update 3]\n\n## What's Next\n[Preview of upcoming content]\n\n---\n*Thank you for reading! [Call to action]*",
        "prompts": ["Update subscribers about", "Share weekly insights on", "Inform readers about"]
    }
}


@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate', methods=['POST'])
def generate_content():
    try:
        data = request.json
        prompt = data.get('prompt', '')
        content_type = data.get('type', 'article')
        tone = data.get('tone', 'professional')
        audience = data.get('audience', 'general')
        
        # Construct the AI prompt
        system_prompt = f"""You are an expert {content_type} writer. Write in a {tone} tone for a {audience} audience. 
        Create high-quality, engaging content that is well-structured and informative."""
        
        response = together_client.chat.completions.create(
            model=MODELS["writing"],
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.7,
        )
        
        content = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "content": content,
            "word_count": len(content.split()),
            "char_count": len(content)
        })
        
    except Exception as e:
        logging.error(f"Error generating content: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/rewrite', methods=['POST'])
def rewrite_content():
    try:
        data = request.json
        text = data.get('text', '')
        mode = data.get('mode', 'improve')
        
        # Different rewrite modes
        rewrite_prompts = {
            "improve": "Improve this text for better clarity, flow, and engagement while maintaining the original meaning:",
            "simplify": "Simplify this text to make it more accessible and easy to understand:",
            "formal": "Rewrite this text in a more formal, professional tone:",
            "casual": "Rewrite this text in a more casual, conversational tone:",
            "seo": "Rewrite this text to be more SEO-friendly while maintaining readability and engagement:"
        }
        
        prompt = f"{rewrite_prompts.get(mode, rewrite_prompts['improve'])}\n\n{text}"
        
        response = together_client.chat.completions.create(
            model=MODELS["writing"],
            messages=[
                {"role": "system", "content": "You are an expert editor and writing assistant. Provide high-quality rewrites that improve the original text."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.7,
        )
        
        rewritten = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "original": text,
            "rewritten": rewritten,
            "word_count": len(rewritten.split()),
            "char_count": len(rewritten)
        })
        
    except Exception as e:
        logging.error(f"Error rewriting content: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/suggestions', methods=['POST'])
def get_suggestions():
    try:
        data = request.json
        text = data.get('text', '')
        
        prompt = f"""Analyze this text and provide suggestions for improvement:
        
        Text: {text}
        
        Please provide:
        1. Grammar and clarity suggestions
        2. Style improvements
        3. Tone adjustments
        4. Overall readability score (1-10)
        
        Format your response as actionable suggestions."""
        
        response = together_client.chat.completions.create(
            model=MODELS["writing"],
            messages=[
                {"role": "system", "content": "You are an expert writing coach. Provide constructive, actionable feedback."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.5,
        )
        
        suggestions = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "suggestions": suggestions
        })
        
    except Exception as e:
        logging.error(f"Error getting suggestions: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/outline', methods=['POST'])
def generate_outline():
    try:
        data = request.json
        topic = data.get('topic', '')
        content_type = data.get('type', 'article')
        
        prompt = f"""Create a detailed outline for a {content_type} about: {topic}
        
        Please provide:
        1. A compelling title
        2. Main sections with subsections
        3. Key points to cover in each section
        4. Estimated word count for each section
        5. Suggested research areas
        
        Format as a structured outline with clear hierarchy."""
        
        response = together_client.chat.completions.create(
            model=MODELS["writing"],
            messages=[
                {"role": "system", "content": "You are an expert content strategist. Create comprehensive, well-structured outlines."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1200,
            temperature=0.6,
        )
        
        outline = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "outline": outline
        })
        
    except Exception as e:
        logging.error(f"Error generating outline: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/keywords', methods=['POST'])
def get_keywords():
    try:
        data = request.json
        topic = data.get('topic', '')
        
        prompt = f"""Generate SEO keywords and content optimization suggestions for: {topic}
        
        Please provide:
        1. Primary keywords (5-10)
        2. Long-tail keywords (10-15)
        3. Related topics and semantic keywords
        4. Content structure recommendations
        5. Meta description suggestions
        
        Focus on search intent and user value."""
        
        response = together_client.chat.completions.create(
            model=MODELS["keywords"],
            messages=[
                {"role": "system", "content": "You are an SEO expert. Provide keyword research and optimization strategies."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.4,
        )
        
        keywords = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "keywords": keywords
        })
        
    except Exception as e:
        logging.error(f"Error getting keywords: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/dream-mode', methods=['POST'])
def dream_mode():
    try:
        data = request.json
        title = data.get('title', '')
        keywords = data.get('keywords', [])
        style = data.get('style', 'professional')
        length = data.get('length', 'medium')
        
        length_guide = {
            'short': '500-800 words',
            'medium': '1000-1500 words',
            'long': '2000+ words'
        }
        
        keyword_text = ', '.join(keywords) if keywords else 'relevant topics'
        
        prompt = f"""Create a comprehensive {length_guide[length]} article with the title: "{title}"
        
        Key topics to cover: {keyword_text}
        Writing style: {style}
        
        Requirements:
        - Engaging introduction that hooks the reader
        - Well-structured body with clear sections
        - Use of relevant keywords naturally
        - Compelling conclusion with call to action
        - Professional formatting with headers
        - Informative and valuable content
        
        Make it publication-ready and engaging."""
        
        response = together_client.chat.completions.create(
            model=MODELS["writing"],
            messages=[
                {"role": "system", "content": f"You are an expert content creator. Write in {style} style and create comprehensive, engaging articles."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=3000,
            temperature=0.7,
        )
        
        content = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "content": content,
            "word_count": len(content.split()),
            "char_count": len(content)
        })
        
    except Exception as e:
        logging.error(f"Error in dream mode: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/templates')
def get_templates():
    return jsonify({
        "success": True,
        "templates": WRITING_TEMPLATES
    })

@app.route('/api/export/<format>', methods=['POST'])
def export_content(format):
    try:
        data = request.json
        content = data.get('content', '')
        title = data.get('title', 'Document')
        
        if format == 'docx':
            # Create Word document
            doc = Document()
            doc.add_heading(title, 0)
            
            # Split content into paragraphs and add to document
            paragraphs = content.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    if para.startswith('#'):
                        # Handle headers
                        level = para.count('#')
                        text = para.lstrip('#').strip()
                        doc.add_heading(text, level)
                    else:
                        doc.add_paragraph(para.strip())
            
            # Save to memory
            doc_io = io.BytesIO()
            doc.save(doc_io)
            doc_io.seek(0)
            
            return send_file(
                doc_io,
                as_attachment=True,
                download_name=f"{title}.docx",
                mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
            
        elif format == 'pdf':
            # Create PDF document
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            
            # Add title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
            )
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))
            
            # Add content
            paragraphs = content.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    if para.startswith('#'):
                        # Handle headers
                        level = para.count('#')
                        text = para.lstrip('#').strip()
                        if level == 1:
                            story.append(Paragraph(text, styles['Heading1']))
                        elif level == 2:
                            story.append(Paragraph(text, styles['Heading2']))
                        else:
                            story.append(Paragraph(text, styles['Heading3']))
                    else:
                        story.append(Paragraph(para.strip(), styles['Normal']))
                    story.append(Spacer(1, 12))
            
            doc.build(story)
            buffer.seek(0)
            
            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{title}.pdf",
                mimetype='application/pdf'
            )
            
        elif format == 'md':
            # Create Markdown file
            md_content = f"# {title}\n\n{content}"
            md_io = io.BytesIO(md_content.encode('utf-8'))
            
            return send_file(
                md_io,
                as_attachment=True,
                download_name=f"{title}.md",
                mimetype='text/markdown'
            )
            
        else:
            return jsonify({"success": False, "error": "Unsupported format"}), 400
            
    except Exception as e:
        logging.error(f"Error exporting content: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/seo-check', methods=['POST'])
def seo_check():
    try:
        data = request.json
        content = data.get('content', '')
        target_keyword = data.get('keyword', '')
        
        prompt = f"""Analyze this content for SEO optimization:
        
        Content: {content}
        Target Keyword: {target_keyword}
        
        Please provide:
        1. SEO health score (1-100)
        2. Keyword density analysis
        3. Content structure assessment (headings, paragraphs)
        4. Readability score
        5. Suggestions for improvement
        6. Meta description recommendation
        7. Title tag suggestions
        
        Be specific and actionable."""
        
        response = together_client.chat.completions.create(
            model=MODELS["keywords"],
            messages=[
                {"role": "system", "content": "You are an SEO expert. Provide detailed SEO analysis and optimization recommendations."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1200,
            temperature=0.3,
        )
        
        analysis = response.choices[0].message.content
        
        return jsonify({
            "success": True,
            "analysis": analysis
        })
        
    except Exception as e:
        logging.error(f"Error in SEO check: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
