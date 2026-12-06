import os
import base64
import io
from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image, ImageDraw, ImageFont
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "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")

@app.route('/')
def index():
    """Serve the main logo maker interface"""
    return render_template('index.html')

@app.route('/api/export', methods=['POST'])
def export_logo():
    """Export logo as PNG with specified dimensions"""
    try:
        data = request.get_json()
        canvas_data = data.get('canvasData', '')
        width = int(data.get('width', 512))
        height = int(data.get('height', 512))
        format_type = data.get('format', 'png').lower()
        
        # Remove data URL prefix
        if canvas_data.startswith('data:image/png;base64,'):
            canvas_data = canvas_data.replace('data:image/png;base64,', '')
        
        # Decode base64 image data
        image_data = base64.b64decode(canvas_data)
        
        # Open image with PIL
        image = Image.open(io.BytesIO(image_data))
        
        # Resize if needed
        if image.size != (width, height):
            image = image.resize((width, height), Image.Resampling.LANCZOS)
        
        # Create output buffer
        output = io.BytesIO()
        
        if format_type == 'png':
            image.save(output, format='PNG', optimize=True)
            mimetype = 'image/png'
            filename = f'logo_{width}x{height}.png'
        elif format_type == 'jpg' or format_type == 'jpeg':
            # Convert to RGB for JPEG (remove transparency)
            if image.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = background
            image.save(output, format='JPEG', quality=95, optimize=True)
            mimetype = 'image/jpeg'
            filename = f'logo_{width}x{height}.jpg'
        else:
            return jsonify({'error': 'Unsupported format'}), 400
        
        output.seek(0)
        
        return send_file(
            output,
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logging.error(f"Export error: {str(e)}")
        return jsonify({'error': 'Export failed'}), 500

@app.route('/api/templates')
def get_templates():
    """Get available logo templates"""
    templates = [
        {
            'id': 'minimal-text',
            'name': 'Minimal Text',
            'preview': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48dGV4dCB4PSIxMDAiIHk9IjUwIiBmb250LWZhbWlseT0iQXJpYWwiIGZvbnQtc2l6ZT0iMjQiIGZpbGw9IiMzMzMiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5MT0dPPC90ZXh0Pjwvc3ZnPg==',
            'data': {
                'objects': [
                    {
                        'type': 'textbox',
                        'text': 'YOUR LOGO',
                        'left': 150,
                        'top': 100,
                        'fontSize': 48,
                        'fontFamily': 'Arial',
                        'fill': '#333333',
                        'fontWeight': 'bold'
                    }
                ]
            }
        },
        {
            'id': 'circle-badge',
            'name': 'Circle Badge',
            'preview': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48Y2lyY2xlIGN4PSIxMDAiIGN5PSI1MCIgcj0iNDAiIGZpbGw9IiM0Mjg1RjQiLz48dGV4dCB4PSIxMDAiIHk9IjUwIiBmb250LWZhbWlseT0iQXJpYWwiIGZvbnQtc2l6ZT0iMTYiIGZpbGw9IndoaXRlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iLjNlbSI+TE9HTzwvdGV4dD48L3N2Zz4=',
            'data': {
                'objects': [
                    {
                        'type': 'circle',
                        'left': 100,
                        'top': 100,
                        'radius': 80,
                        'fill': '#4285F4',
                        'stroke': '#333333',
                        'strokeWidth': 2
                    },
                    {
                        'type': 'textbox',
                        'text': 'LOGO',
                        'left': 150,
                        'top': 130,
                        'fontSize': 32,
                        'fontFamily': 'Arial',
                        'fill': 'white',
                        'fontWeight': 'bold'
                    }
                ]
            }
        },
        {
            'id': 'square-modern',
            'name': 'Square Modern',
            'preview': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB4PSI2MCIgeT0iMTAiIHdpZHRoPSI4MCIgaGVpZ2h0PSI4MCIgZmlsbD0iIzM0QTg1MyIgcng9IjEwIi8+PHRleHQgeD0iMTAwIiB5PSI1MCIgZm9udC1mYW1pbHk9IkFyaWFsIiBmb250LXNpemU9IjE2IiBmaWxsPSJ3aGl0ZSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkxPR088L3RleHQ+PC9zdmc+',
            'data': {
                'objects': [
                    {
                        'type': 'rect',
                        'left': 100,
                        'top': 100,
                        'width': 160,
                        'height': 160,
                        'fill': '#34A853',
                        'stroke': '#333333',
                        'strokeWidth': 2,
                        'rx': 20,
                        'ry': 20
                    },
                    {
                        'type': 'textbox',
                        'text': 'LOGO',
                        'left': 150,
                        'top': 130,
                        'fontSize': 32,
                        'fontFamily': 'Arial',
                        'fill': 'white',
                        'fontWeight': 'bold'
                    }
                ]
            }
        },
        {
            'id': 'tech-startup',
            'name': 'Tech Startup',
            'preview': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cG9seWdvbiBwb2ludHM9IjEwMCwyMCAxMjAsNDAgMTAwLDYwIDgwLDQwIiBmaWxsPSIjRkY2QzM3Ii8+PHRleHQgeD0iMTAwIiB5PSI4MCIgZm9udC1mYW1pbHk9IkFyaWFsIiBmb250LXNpemU9IjE2IiBmaWxsPSIjMzMzIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iLjNlbSI+VEVDSDwvdGV4dD48L3N2Zz4=',
            'data': {
                'objects': [
                    {
                        'type': 'polygon',
                        'left': 150,
                        'top': 80,
                        'points': [
                            {'x': 0, 'y': -40},
                            {'x': 40, 'y': 0},
                            {'x': 0, 'y': 40},
                            {'x': -40, 'y': 0}
                        ],
                        'fill': '#FF6C37'
                    },
                    {
                        'type': 'textbox',
                        'text': 'TECH',
                        'left': 150,
                        'top': 180,
                        'fontSize': 24,
                        'fontFamily': 'Arial',
                        'fill': '#333333',
                        'fontWeight': 'bold'
                    }
                ]
            }
        },
        {
            'id': 'creative-agency',
            'name': 'Creative Agency',
            'preview': 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZWxsaXBzZSBjeD0iODAiIGN5PSI0MCIgcng9IjMwIiByeT0iMjAiIGZpbGw9IiNFOTFFNjMiIHRyYW5zZm9ybT0icm90YXRlKC0xNSA4MCA0MCkiLz48ZWxsaXBzZSBjeD0iMTIwIiBjeT0iNjAiIHJ4PSIzMCIgcnk9IjIwIiBmaWxsPSIjRjU5RTBCIiB0cmFuc2Zvcm09InJvdGF0ZSgxNSAxMjAgNjApIi8+PHRleHQgeD0iMTAwIiB5PSI4NSIgZm9udC1mYW1pbHk9IkFyaWFsIiBmb250LXNpemU9IjE0IiBmaWxsPSIjMzMzIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iLjNlbSI+Q1JFQVRJVEU8L3RleHQ+PC9zdmc+',
            'data': {
                'objects': [
                    {
                        'type': 'ellipse',
                        'left': 120,
                        'top': 80,
                        'rx': 60,
                        'ry': 40,
                        'fill': '#E91E63',
                        'angle': -15
                    },
                    {
                        'type': 'ellipse',
                        'left': 180,
                        'top': 120,
                        'rx': 60,
                        'ry': 40,
                        'fill': '#F59E0B',
                        'angle': 15
                    },
                    {
                        'type': 'textbox',
                        'text': 'CREATIVE',
                        'left': 150,
                        'top': 200,
                        'fontSize': 20,
                        'fontFamily': 'Arial',
                        'fill': '#333333',
                        'fontWeight': 'bold'
                    }
                ]
            }
        }
    ]
    return jsonify(templates)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
