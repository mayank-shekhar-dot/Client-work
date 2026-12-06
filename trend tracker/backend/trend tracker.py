            #!/usr/bin/env python3
       #!/usr/bin/env python3
"""
TrendScope - AI-Powered Trend Tracker
"""

from flask import Flask, render_template, request, jsonify
import json
import datetime
import os
import requests

app = Flask(__name__, template_folder='../templates')  # Explicit path if needed

@app.route('/')
def index():
    return render_template('trend tracker.html')  # Must match filename in templates/


# OpenAI API Key
OPENAI_API_KEY = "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"

# Sample trending data
TRENDING_DATA = [
    {
        "id": 1,
        "title": "AI Design Automation",
        "platform": "Twitter",
        "category": "Technology",
        "description": "AI company releases major updates to design automation tools, causing widespread discussion about artificial intelligence capabilities and future implications.",
        "hashtag": "#AIDesign",
        "mentions": 2340,
        "likes": 8700,
        "shares": 1200,
        "growth_rate": 24,
        "confidence": 92,
        "sentiment": "positive",
        "ai_insight": "This trend shows 340% increase in mentions over the past 6 hours. Sentiment analysis indicates 78% positive reactions with high engagement on technical discussions.",
        "status": "hot",
        "detected_at": "2024-01-15T10:30:00Z"
    },
    {
        "id": 2,
        "title": "Mobile UI Trends 2024",
        "platform": "TikTok",
        "category": "Design",
        "description": "Mobile interface designers worldwide discuss upcoming design trends and user experience predictions for the year.",
        "hashtag": "#MobileUI2024",
        "mentions": 890,
        "likes": 15200,
        "shares": 3400,
        "growth_rate": 18,
        "confidence": 87,
        "sentiment": "positive",
        "ai_insight": "Peak engagement expected during design conference announcements. Geographic data shows highest interest in North America and Europe regions.",
        "status": "rising",
        "detected_at": "2024-01-15T09:15:00Z"
    },
    {
        "id": 3,
        "title": "Data Privacy Controls",
        "platform": "YouTube",
        "category": "Privacy",
        "description": "Tech companies and privacy advocates share updates on user data protection initiatives and policy developments.",
        "hashtag": "#DataPrivacy",
        "mentions": 654,
        "likes": 9800,
        "shares": 2100,
        "growth_rate": -8,
        "confidence": 79,
        "sentiment": "neutral",
        "ai_insight": "Consistent engagement with 82% of discussions focusing on GDPR compliance solutions. Strong correlation with policy announcement timings.",
        "status": "steady",
        "detected_at": "2024-01-15T08:45:00Z"
    },
    {
        "id": 4,
        "title": "Customer Experience AI",
        "platform": "Reddit",
        "category": "Business",
        "description": "Businesses discuss implementing AI-powered customer service automation and experience enhancement tools.",
        "hashtag": "#CustomerExperienceAI",
        "mentions": 2100,
        "likes": 12400,
        "shares": 4780,
        "growth_rate": 45,
        "confidence": 95,
        "sentiment": "positive",
        "ai_insight": "Strong correlation with customer satisfaction metrics. Discussion topics include chatbot implementation and automated response systems.",
        "status": "hot",
        "detected_at": "2024-01-15T11:20:00Z"
    }
]

# Customer service templates
INQUIRY_TEMPLATES = [
    {
        "id": 1,
        "name": "Project Timeline Questions",
        "category": "Timeline",
        "description": "Auto-respond to delivery and milestone queries",
        "template": "Thank you for your inquiry about project timelines. Our typical design projects follow a structured timeline: Discovery & Planning (1-2 weeks), Design Phase (2-3 weeks), Revisions (1 week), and Final Delivery (1 week). I'll send you a detailed timeline specific to your project requirements shortly.",
        "accuracy": 89,
        "active": True
    },
    {
        "id": 2,
        "name": "Design Revision Requests",
        "category": "Revisions", 
        "description": "Handle feedback and change requests automatically",
        "template": "I appreciate your feedback on the design. I include up to 3 rounds of revisions in all my packages. For this request, I'll implement your changes and have the updated designs ready within 2-3 business days. Additional revisions beyond the included rounds are available at $50 per round.",
        "accuracy": 92,
        "active": True
    },
    {
        "id": 3,
        "name": "Pricing & Package Inquiries",
        "category": "Pricing",
        "description": "Provide instant quotes and service details",
        "template": "Thank you for your interest in my design services. My packages start at $500 for basic logo design, $1,500 for complete brand identity, and $3,000 for comprehensive brand strategy including guidelines. Each package includes multiple concepts, revisions, and final files. I'd be happy to create a custom quote based on your specific needs.",
        "accuracy": 86,
        "active": True
    },
    {
        "id": 4,
        "name": "Technical Specifications",
        "category": "Technical",
        "description": "Answer technical design and compatibility questions",
        "template": "For technical specifications, I deliver all designs in multiple formats: AI, EPS, PDF, PNG, and JPG. Logo designs are provided in vector format for scalability. All files are optimized for both print (CMYK, 300 DPI) and digital use (RGB, 72 DPI). I also provide style guides with color codes, fonts, and usage guidelines.",
        "accuracy": 94,
        "active": True
    }
]

def generate_ai_response(prompt: str) -> str:
    """Generate AI response using OpenAI API"""
    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an AI assistant helping designers with customer inquiries. Provide professional, helpful, and personalized responses. Keep responses concise but comprehensive, addressing the customer's specific needs."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                "max_tokens": 300,
                "temperature": 0.7
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return data['choices'][0]['message']['content']
        else:
            return f"AI service temporarily unavailable (Status: {response.status_code})"
            
    except Exception as e:
        return f"AI response temporarily unavailable: {str(e)}"

def generate_trend_insight(title: str, mentions: int, growth_rate: float) -> str:
    """Generate AI insight for trending topics"""
    prompt = f'Analyze this trending topic: "{title}" with {mentions} mentions and {growth_rate}% growth rate. Provide a brief insight about why it\'s trending and its potential impact.'
    return generate_ai_response(prompt)


@app.route('/api/trends')
def get_trends():
    """Get trending topics with optional filters"""
    category = request.args.get('category', 'all')
    platform = request.args.get('platform', 'all')
    
    trends = TRENDING_DATA.copy()
    
    if category != 'all':
        trends = [t for t in trends if t['category'].lower() == category.lower()]
    
    if platform != 'all':
        trends = [t for t in trends if t['platform'].lower() == platform.lower()]
    
    # Sort by mentions descending
    trends.sort(key=lambda x: x['mentions'], reverse=True)
    
    return jsonify(trends)

@app.route('/api/inquiry-templates')
def get_templates():
    """Get customer inquiry templates"""
    active_templates = [t for t in INQUIRY_TEMPLATES if t['active']]
    return jsonify(active_templates)

@app.route('/api/customer-inquiry', methods=['POST'])
def handle_inquiry():
    """Process customer inquiry with AI response"""
    data = request.json
    
    if not data or 'subject' not in data or 'message' not in data:
        return jsonify({'error': 'Subject and message are required'}), 400
    
    subject = data['subject']
    message = data['message']
    customer_email = data.get('email', 'anonymous@example.com')
    
    # Find matching template
    ai_response = ""
    template_id = None
    
    message_lower = message.lower()
    subject_lower = subject.lower()
    
    for template in INQUIRY_TEMPLATES:
        category = template['category'].lower()
        if (category in message_lower or category in subject_lower or
            (category == "timeline" and ("when" in message_lower or "deadline" in message_lower)) or
            (category == "pricing" and ("cost" in message_lower or "price" in message_lower)) or
            (category == "revisions" and ("change" in message_lower or "edit" in message_lower)) or
            (category == "technical" and ("format" in message_lower or "file" in message_lower))):
            template_id = template['id']
            ai_response = template['template']
            break
    
    # If no template matches, generate custom AI response
    if not ai_response:
        prompt = f'Customer inquiry: "{subject}" - "{message}". Please provide a professional response as a designer helping with customer service.'
        ai_response = generate_ai_response(prompt)
    
    response_data = {
        'id': len(TRENDING_DATA) + 1,
        'customer_email': customer_email,
        'subject': subject,
        'message': message,
        'template_id': template_id,
        'ai_response': ai_response,
        'status': 'processed',
        'processed_at': datetime.datetime.now().isoformat()
    }
    
    return jsonify(response_data)

@app.route('/api/ai/insight', methods=['POST'])
def generate_insight():
    """Generate AI insight for trends"""
    data = request.json
    
    if not data or 'prompt' not in data:
        return jsonify({'error': 'Prompt is required'}), 400
    
    insight = generate_ai_response(data['prompt'])
    return jsonify({'insight': insight})

@app.route('/api/dashboard/stats')
def dashboard_stats():
    """Get dashboard statistics"""
    active_trends = len([t for t in TRENDING_DATA if t['status'] in ['hot', 'rising']])
    total_mentions = sum(t['mentions'] for t in TRENDING_DATA)
    
    stats = {
        'active_trends': active_trends,
        'ai_predictions': 94.2,
        'global_reach': total_mentions,
        'response_time': 0.8
    }
    
    return jsonify(stats)

# Complete HTML Template with embedded CSS and JavaScript
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TrendScope AI - Trend Tracker Dashboard</title>
    <meta name="description" content="AI-powered trend tracking dashboard with automated customer service for designers and businesses.">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: #0f172a;
            color: #f8fafc;
            line-height: 1.6;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 1rem;
        }

        /* Header */
        .header {
            background: #1e293b;
            border-bottom: 1px solid #334155;
            padding: 1rem 0;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .header-content {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .logo-icon {
            width: 2rem;
            height: 2rem;
            background: linear-gradient(135deg, #8b5cf6, #a855f7);
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
        }

        .logo-text {
            font-size: 1.25rem;
            font-weight: 700;
            background: linear-gradient(135deg, #8b5cf6, #a855f7);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .search-bar {
            position: relative;
            max-width: 24rem;
            flex-grow: 1;
            margin: 0 2rem;
        }

        .search-input {
            width: 100%;
            padding: 0.75rem 1rem 0.75rem 2.5rem;
            background: #334155;
            border: 1px solid #475569;
            border-radius: 0.5rem;
            color: #f8fafc;
            outline: none;
            transition: all 0.2s;
        }

        .search-input:focus {
            border-color: #8b5cf6;
            box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.1);
        }

        .search-icon {
            position: absolute;
            left: 0.75rem;
            top: 50%;
            transform: translateY(-50%);
            color: #94a3b8;
        }

        .header-actions {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .btn {
            padding: 0.5rem 1rem;
            border: none;
            border-radius: 0.375rem;
            cursor: pointer;
            font-weight: 500;
            transition: all 0.2s;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
        }

        .btn-primary {
            background: #8b5cf6;
            color: white;
        }

        .btn-primary:hover {
            background: #7c3aed;
        }

        .btn-primary:disabled {
            background: #6b7280;
            cursor: not-allowed;
        }

        .btn-ghost {
            background: transparent;
            color: #94a3b8;
        }

        .btn-ghost:hover {
            color: #f8fafc;
            background: #334155;
        }

        /* Sidebar */
        .layout {
            display: flex;
        }

        .sidebar {
            width: 16rem;
            background: #1e293b;
            border-right: 1px solid #334155;
            min-height: calc(100vh - 4rem);
            padding: 1.5rem;
        }

        .nav-section {
            margin-bottom: 2rem;
        }

        .nav-title {
            font-size: 0.75rem;
            font-weight: 600;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.75rem;
        }

        .nav-link {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.75rem;
            border-radius: 0.5rem;
            color: #94a3b8;
            text-decoration: none;
            transition: all 0.2s;
            margin-bottom: 0.25rem;
            cursor: pointer;
        }

        .nav-link:hover, .nav-link.active {
            color: #f8fafc;
            background: #8b5cf6;
        }

        /* Main Content */
        .main-content {
            flex: 1;
            padding: 1.5rem;
        }

        /* Cards */
        .card {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 0.75rem;
            overflow: hidden;
        }

        .card-header {
            padding: 1.5rem;
            border-bottom: 1px solid #334155;
        }

        .card-title {
            font-size: 1.125rem;
            font-weight: 600;
            color: #f8fafc;
        }

        .card-content {
            padding: 1.5rem;
        }

        /* Grid */
        .grid {
            display: grid;
            gap: 1.5rem;
        }

        .grid-cols-1 { grid-template-columns: repeat(1, 1fr); }
        .grid-cols-2 { grid-template-columns: repeat(2, 1fr); }
        .grid-cols-3 { grid-template-columns: repeat(3, 1fr); }
        .grid-cols-4 { grid-template-columns: repeat(4, 1fr); }

        @media (min-width: 768px) {
            .md\\:grid-cols-2 { grid-template-columns: repeat(2, 1fr); }
            .md\\:grid-cols-3 { grid-template-columns: repeat(3, 1fr); }
            .md\\:grid-cols-4 { grid-template-columns: repeat(4, 1fr); }
        }

        @media (min-width: 1024px) {
            .lg\\:grid-cols-2 { grid-template-columns: repeat(2, 1fr); }
            .lg\\:grid-cols-3 { grid-template-columns: repeat(3, 1fr); }
            .lg\\:grid-cols-4 { grid-template-columns: repeat(4, 1fr); }
        }

        /* Stats Cards */
        .stat-card {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 0.75rem;
            padding: 1.5rem;
        }

        .stat-content {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .stat-info h3 {
            font-size: 0.875rem;
            color: #94a3b8;
            margin-bottom: 0.5rem;
        }

        .stat-info .value {
            font-size: 1.75rem;
            font-weight: 700;
            color: #f8fafc;
            margin-bottom: 0.25rem;
        }

        .stat-info .change {
            font-size: 0.875rem;
            color: #10b981;
        }

        .stat-icon {
            width: 3rem;
            height: 3rem;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
        }

        .icon-blue { background: rgba(59, 130, 246, 0.2); color: #60a5fa; }
        .icon-purple { background: rgba(139, 92, 246, 0.2); color: #a78bfa; }
        .icon-cyan { background: rgba(6, 182, 212, 0.2); color: #22d3ee; }
        .icon-green { background: rgba(16, 185, 129, 0.2); color: #34d399; }

        /* Trend Cards */
        .trend-card {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 0.75rem;
            padding: 1.5rem;
            transition: all 0.2s;
            cursor: pointer;
        }

        .trend-card:hover {
            transform: translateY(-2px);
            border-color: rgba(139, 92, 246, 0.5);
        }

        .trend-header {
            display: flex;
            align-items: start;
            justify-content: space-between;
            margin-bottom: 1rem;
        }

        .trend-title {
            font-weight: 600;
            color: #f8fafc;
            margin-bottom: 0.25rem;
        }

        .trend-meta {
            font-size: 0.75rem;
            color: #94a3b8;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .badge {
            padding: 0.25rem 0.5rem;
            border-radius: 0.375rem;
            font-size: 0.75rem;
            font-weight: 500;
        }

        .badge-hot { background: #dc2626; color: white; }
        .badge-rising { background: #16a34a; color: white; }
        .badge-steady { background: #2563eb; color: white; }

        .trend-description {
            color: #d1d5db;
            font-size: 0.875rem;
            margin-bottom: 1rem;
            line-height: 1.5;
        }

        .ai-insight {
            background: rgba(37, 99, 235, 0.2);
            border-left: 4px solid #2563eb;
            padding: 0.75rem;
            border-radius: 0 0.5rem 0.5rem 0;
            margin-bottom: 1rem;
        }

        .ai-insight-header {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.25rem;
        }

        .ai-insight-text {
            font-size: 0.75rem;
            color: #93c5fd;
        }

        .trend-stats {
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 0.875rem;
            color: #94a3b8;
        }

        .stat-group {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .stat-item {
            display: flex;
            align-items: center;
            gap: 0.25rem;
        }

        .text-green-400 { color: #4ade80; }
        .text-red-400 { color: #f87171; }
        .text-yellow-400 { color: #facc15; }

        /* Filters */
        .filters {
            display: flex;
            flex-wrap: wrap;
            gap: 0.75rem;
            margin-bottom: 1.5rem;
        }

        .filter-btn {
            padding: 0.5rem 1rem;
            border: 1px solid #475569;
            border-radius: 0.375rem;
            background: transparent;
            color: #d1d5db;
            cursor: pointer;
            transition: all 0.2s;
        }

        .filter-btn:hover, .filter-btn.active {
            background: #8b5cf6;
            border-color: #8b5cf6;
            color: white;
        }

        /* Customer Service Modal */
        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }

        .modal {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 0.75rem;
            width: 90%;
            max-width: 32rem;
            max-height: 90vh;
            overflow-y: auto;
        }

        .modal-header {
            padding: 1.5rem;
            border-bottom: 1px solid #334155;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .modal-content {
            padding: 1.5rem;
        }

        .form-group {
            margin-bottom: 1rem;
        }

        .form-label {
            display: block;
            margin-bottom: 0.5rem;
            color: #f8fafc;
            font-weight: 500;
        }

        .form-input, .form-textarea {
            width: 100%;
            padding: 0.75rem;
            background: #334155;
            border: 1px solid #475569;
            border-radius: 0.375rem;
            color: #f8fafc;
            outline: none;
            transition: border-color 0.2s;
        }

        .form-input:focus, .form-textarea:focus {
            border-color: #8b5cf6;
        }

        .form-textarea {
            min-height: 6rem;
            resize: vertical;
        }

        /* Templates Panel */
        .templates-grid {
            display: grid;
            gap: 1rem;
            margin-bottom: 1.5rem;
        }

        .template-card {
            background: rgba(51, 65, 85, 0.5);
            border: 1px solid #475569;
            border-radius: 0.5rem;
            padding: 1rem;
            cursor: pointer;
            transition: all 0.2s;
        }

        .template-card:hover {
            border-color: rgba(139, 92, 246, 0.5);
        }

        .template-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.5rem;
        }

        .template-name {
            font-weight: 500;
            color: #f8fafc;
        }

        .template-accuracy {
            font-size: 0.75rem;
            color: #34d399;
        }

        .template-description {
            font-size: 0.875rem;
            color: #94a3b8;
        }

        /* Success notice */
        .success-notice {
            background: rgba(16, 185, 129, 0.2);
            border: 1px solid #10b981;
            border-radius: 0.5rem;
            padding: 1rem;
            margin-bottom: 1rem;
            color: #10b981;
        }

        /* Response area styling */
        .response-area {
            background: rgba(37, 99, 235, 0.2);
            border-radius: 0.5rem;
            padding: 1rem;
            margin-top: 1rem;
        }

        /* Utility Classes */
        .hidden { display: none !important; }
        .text-center { text-align: center; }
        .text-sm { font-size: 0.875rem; }
        .text-xs { font-size: 0.75rem; }
        .font-medium { font-weight: 500; }
        .font-semibold { font-weight: 600; }
        .mb-4 { margin-bottom: 1rem; }
        .mb-6 { margin-bottom: 1.5rem; }
        .mt-4 { margin-top: 1rem; }
        .p-4 { padding: 1rem; }
        .flex { display: flex; }
        .items-center { align-items: center; }
        .justify-between { justify-content: space-between; }
        .gap-2 { gap: 0.5rem; }
        .gap-4 { gap: 1rem; }

        /* Responsive */
        @media (max-width: 1024px) {
            .sidebar {
                width: 14rem;
            }
        }

        @media (max-width: 768px) {
            .layout {
                flex-direction: column;
            }
            
            .sidebar {
                width: 100%;
                min-height: auto;
            }
            
            .header-content {
                flex-wrap: wrap;
                gap: 1rem;
            }
            
            .search-bar {
                order: 3;
                margin: 0;
                max-width: 100%;
            }
        }

        /* Loading Animation */
        .loading {
            display: inline-block;
            width: 1rem;
            height: 1rem;
            border: 2px solid #475569;
            border-radius: 50%;
            border-top-color: #8b5cf6;
            animation: spin 1s ease-in-out infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <!-- Header -->
    <header class="header">
        <div class="container">
            <div class="header-content">
                <div class="logo">
                    <div class="logo-icon">
                        <i class="fas fa-chart-line"></i>
                    </div>
                    <h1 class="logo-text">TrendScope AI</h1>
                </div>
                
                <div class="search-bar">
                    <i class="fas fa-search search-icon"></i>
                    <input type="text" class="search-input" placeholder="Search trends, topics, or keywords..." id="searchInput">
                </div>
                
                <div class="header-actions">
                    <button class="btn btn-ghost" onclick="toggleCustomerService()">
                        <i class="fas fa-robot"></i>
                        AI Customer Service
                    </button>
                    <button class="btn btn-ghost">
                        <i class="fas fa-bell"></i>
                    </button>
                    <button class="btn btn-ghost" onclick="toggleTheme()">
                        <i class="fas fa-moon" id="themeIcon"></i>
                    </button>
                </div>
            </div>
        </div>
    </header>

    <div class="layout">
        <!-- Sidebar -->
        <aside class="sidebar">
            <nav>
                <div class="nav-section">
                    <h3 class="nav-title">Dashboard</h3>
                    <a href="#" class="nav-link active">
                        <i class="fas fa-home"></i>
                        <span>Overview</span>
                    </a>
                    <a href="#" class="nav-link">
                        <i class="fas fa-chart-bar"></i>
                        <span>Analytics</span>
                    </a>
                    <a href="#" class="nav-link">
                        <i class="fas fa-brain"></i>
                        <span>AI Insights</span>
                    </a>
                </div>
                
                <div class="nav-section">
                    <h3 class="nav-title">Categories</h3>
                    <div class="nav-link" onclick="filterByCategory('all')">
                        <i class="fas fa-globe"></i>
                        <span>All Categories</span>
                    </div>
                    <div class="nav-link" onclick="filterByCategory('technology')">
                        <i class="fas fa-laptop"></i>
                        <span>Technology</span>
                    </div>
                    <div class="nav-link" onclick="filterByCategory('design')">
                        <i class="fas fa-paint-brush"></i>
                        <span>Design</span>
                    </div>
                    <div class="nav-link" onclick="filterByCategory('business')">
                        <i class="fas fa-briefcase"></i>
                        <span>Business</span>
                    </div>
                </div>
                
                <div class="nav-section">
                    <h3 class="nav-title">Platforms</h3>
                    <div class="nav-link" onclick="filterByPlatform('all')">
                        <i class="fas fa-globe"></i>
                        <span>All Platforms</span>
                    </div>
                    <div class="nav-link" onclick="filterByPlatform('twitter')">
                        <i class="fab fa-twitter"></i>
                        <span>Twitter</span>
                    </div>
                    <div class="nav-link" onclick="filterByPlatform('tiktok')">
                        <i class="fab fa-tiktok"></i>
                        <span>TikTok</span>
                    </div>
                    <div class="nav-link" onclick="filterByPlatform('youtube')">
                        <i class="fab fa-youtube"></i>
                        <span>YouTube</span>
                    </div>
                </div>
            </nav>
        </aside>

        <!-- Main Content -->
        <main class="main-content">
            <!-- Stats Overview -->
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 mb-6">
                <div class="stat-card">
                    <div class="stat-content">
                        <div class="stat-info">
                            <h3>Active Trends</h3>
                            <div class="value" id="activeTrends">2.8K</div>
                            <div class="change">
                                <i class="fas fa-trending-up"></i>
                                +12.3% from yesterday
                            </div>
                        </div>
                        <div class="stat-icon icon-blue">
                            <i class="fas fa-fire"></i>
                        </div>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-content">
                        <div class="stat-info">
                            <h3>AI Predictions</h3>
                            <div class="value" id="aiPredictions">94.2%</div>
                            <div class="change">
                                <i class="fas fa-trending-up"></i>
                                Accuracy rate
                            </div>
                        </div>
                        <div class="stat-icon icon-purple">
                            <i class="fas fa-brain"></i>
                        </div>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-content">
                        <div class="stat-info">
                            <h3>Global Reach</h3>
                            <div class="value" id="globalReach">45.8M</div>
                            <div class="change">
                                <i class="fas fa-globe"></i>
                                Total impressions
                            </div>
                        </div>
                        <div class="stat-icon icon-cyan">
                            <i class="fas fa-globe-americas"></i>
                        </div>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-content">
                        <div class="stat-info">
                            <h3>Response Time</h3>
                            <div class="value" id="responseTime">0.8s</div>
                            <div class="change">
                                <i class="fas fa-clock"></i>
                                Avg. AI analysis
                            </div>
                        </div>
                        <div class="stat-icon icon-green">
                            <i class="fas fa-tachometer-alt"></i>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Chart Section -->
            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                <div class="card" style="grid-column: span 2;">
                    <div class="card-header">
                        <h2 class="card-title">Trend Activity</h2>
                    </div>
                    <div class="card-content">
                        <canvas id="trendChart" style="height: 300px;"></canvas>
                    </div>
                </div>
                
                <div class="card">
                    <div class="card-header">
                        <h2 class="card-title">AI Insights</h2>
                    </div>
                    <div class="card-content">
                        <div class="space-y-4" id="aiInsights">
                            <div class="ai-insight">
                                <div class="ai-insight-header">
                                    <i class="fas fa-lightbulb text-yellow-400"></i>
                                    <span class="text-xs font-medium">Prediction</span>
                                </div>
                                <p class="ai-insight-text">AI-powered automation showing 340% growth</p>
                            </div>
                            <div class="ai-insight">
                                <div class="ai-insight-header">
                                    <i class="fas fa-chart-line text-green-400"></i>
                                    <span class="text-xs font-medium">Analysis</span>
                                </div>
                                <p class="ai-insight-text">Sentiment analysis: 72% positive today</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Filters -->
            <div class="card mb-6">
                <div class="card-header">
                    <h2 class="card-title">Filters</h2>
                </div>
                <div class="card-content">
                    <div class="filters" id="categoryFilters">
                        <button class="filter-btn active" onclick="filterByCategory('all')">All Categories</button>
                        <button class="filter-btn" onclick="filterByCategory('technology')">Technology</button>
                        <button class="filter-btn" onclick="filterByCategory('design')">Design</button>
                        <button class="filter-btn" onclick="filterByCategory('business')">Business</button>
                        <button class="filter-btn" onclick="filterByCategory('privacy')">Privacy</button>
                    </div>
                </div>
            </div>

            <!-- Trending Topics -->
            <div class="mb-6">
                <div class="flex items-center justify-between mb-4">
                    <h2 style="font-size: 1.25rem; font-weight: 600;">Trending Now</h2>
                    <button class="btn btn-primary" onclick="refreshTrends()">
                        <i class="fas fa-sync-alt"></i>
                        Refresh
                    </button>
                </div>
                
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6" id="trendsContainer">
                    <!-- Trends will be loaded here -->
                </div>
            </div>

            <!-- Customer Service Templates -->
            <div class="card">
                <div class="card-header">
                    <h2 class="card-title">AI Customer Service Automation</h2>
                </div>
                <div class="card-content">
                    <div class="success-notice">
                        <div class="flex items-center gap-2 mb-2">
                            <i class="fas fa-check-circle"></i>
                            <strong>OpenAI Integration Active</strong>
                        </div>
                        <p class="text-sm">AI-powered customer service is fully operational with real-time response generation.</p>
                    </div>
                    
                    <div class="templates-grid" id="templatesContainer">
                        <!-- Templates will be loaded here -->
                    </div>
                    <button class="btn btn-primary" onclick="toggleCustomerService()">
                        <i class="fas fa-robot"></i>
                        Test AI Customer Service
                    </button>
                </div>
            </div>
        </main>
    </div>

    <!-- Customer Service Modal -->
    <div id="customerServiceModal" class="modal-overlay hidden">
        <div class="modal">
            <div class="modal-header">
                <h3 class="font-semibold">AI Customer Service</h3>
                <button onclick="toggleCustomerService()" class="btn btn-ghost">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="modal-content">
                <form id="customerServiceForm" onsubmit="handleCustomerInquiry(event)">
                    <div class="form-group">
                        <label class="form-label">Email</label>
                        <input type="email" class="form-input" name="email" placeholder="your@email.com">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Subject *</label>
                        <input type="text" class="form-input" name="subject" placeholder="What's your question about?" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label">Message *</label>
                        <textarea class="form-textarea" name="message" placeholder="Describe your inquiry..." required></textarea>
                    </div>
                    <button type="submit" class="btn btn-primary" style="width: 100%;">
                        <i class="fas fa-paper-plane"></i>
                        Send Message
                    </button>
                </form>
                
                <div id="aiResponse" class="hidden response-area">
                    <h4 class="font-medium mb-2">AI Response:</h4>
                    <p id="responseText"></p>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Global state
        let currentCategory = 'all';
        let currentPlatform = 'all';
        let trendsData = [];
        let templatesData = [];

        // Initialize the application
        document.addEventListener('DOMContentLoaded', function() {
            loadDashboardStats();
            loadTrends();
            loadTemplates();
            initChart();
            
            // Auto-refresh data every 30 seconds
            setInterval(() => {
                loadDashboardStats();
                loadTrends();
            }, 30000);
        });

        // Load dashboard statistics
        async function loadDashboardStats() {
            try {
                const response = await fetch('/api/dashboard/stats');
                const stats = await response.json();
                
                document.getElementById('activeTrends').textContent = formatNumber(stats.active_trends);
                document.getElementById('aiPredictions').textContent = stats.ai_predictions + '%';
                document.getElementById('globalReach').textContent = formatNumber(stats.global_reach);
                document.getElementById('responseTime').textContent = stats.response_time + 's';
            } catch (error) {
                console.error('Failed to load dashboard stats:', error);
            }
        }

        // Load trending topics
        async function loadTrends() {
            try {
                const params = new URLSearchParams();
                if (currentCategory !== 'all') params.append('category', currentCategory);
                if (currentPlatform !== 'all') params.append('platform', currentPlatform);
                
                const response = await fetch(`/api/trends?${params}`);
                trendsData = await response.json();
                renderTrends();
            } catch (error) {
                console.error('Failed to load trends:', error);
                document.getElementById('trendsContainer').innerHTML = '<p class="text-center">Failed to load trends</p>';
            }
        }

        // Load customer service templates
        async function loadTemplates() {
            try {
                const response = await fetch('/api/inquiry-templates');
                templatesData = await response.json();
                renderTemplates();
            } catch (error) {
                console.error('Failed to load templates:', error);
            }
        }

        // Render trending topics
        function renderTrends() {
            const container = document.getElementById('trendsContainer');
            
            if (trendsData.length === 0) {
                container.innerHTML = '<p class="text-center">No trends found for the selected filters</p>';
                return;
            }
            
            container.innerHTML = trendsData.map(trend => `
                <div class="trend-card">
                    <div class="trend-header">
                        <div>
                            <h3 class="trend-title">${trend.hashtag || '#' + trend.title.replace(/\s+/g, '')}</h3>
                            <div class="trend-meta">
                                <i class="${getPlatformIcon(trend.platform)}"></i>
                                ${trend.platform} • ${trend.category}
                            </div>
                        </div>
                        <span class="badge ${getBadgeClass(trend.status)}">${capitalizeFirst(trend.status)}</span>
                    </div>
                    
                    <p class="trend-description">${trend.description}</p>
                    
                    ${trend.ai_insight ? `
                        <div class="ai-insight">
                            <div class="ai-insight-header">
                                <i class="fas fa-robot"></i>
                                <span class="text-xs font-medium">AI Insight</span>
                            </div>
                            <p class="ai-insight-text">${trend.ai_insight}</p>
                        </div>
                    ` : ''}
                    
                    <div class="trend-stats">
                        <div class="stat-group">
                            <div class="stat-item">
                                <i class="fas fa-heart"></i>
                                <span>${formatNumber(trend.likes)}</span>
                            </div>
                            <div class="stat-item">
                                <i class="fas fa-share"></i>
                                <span>${formatNumber(trend.shares)}</span>
                            </div>
                            <div class="stat-item ${getGrowthClass(trend.growth_rate)}">
                                <i class="fas ${getGrowthIcon(trend.growth_rate)}"></i>
                                <span>${Math.abs(trend.growth_rate)}%</span>
                            </div>
                        </div>
                        <div class="stat-item">
                            <span>Confidence: ${trend.confidence}%</span>
                        </div>
                    </div>
                </div>
            `).join('');
        }

        // Render customer service templates
        function renderTemplates() {
            const container = document.getElementById('templatesContainer');
            container.innerHTML = templatesData.map(template => `
                <div class="template-card">
                    <div class="template-header">
                        <div class="template-name">${template.name}</div>
                        <div class="template-accuracy">${template.accuracy}% accuracy</div>
                    </div>
                    <div class="template-description">${template.description}</div>
                </div>
            `).join('');
        }

        // Filter functions
        function filterByCategory(category) {
            currentCategory = category;
            updateActiveFilter('categoryFilters', category);
            loadTrends();
        }

        function filterByPlatform(platform) {
            currentPlatform = platform;
            loadTrends();
        }

        function updateActiveFilter(containerId, activeValue) {
            const container = document.getElementById(containerId);
            const buttons = container.querySelectorAll('.filter-btn');
            buttons.forEach(btn => {
                btn.classList.remove('active');
                if (btn.textContent.toLowerCase().includes(activeValue) || 
                    (activeValue === 'all' && btn.textContent.includes('All'))) {
                    btn.classList.add('active');
                }
            });
        }

        // Customer service modal
        function toggleCustomerService() {
            const modal = document.getElementById('customerServiceModal');
            modal.classList.toggle('hidden');
            
            if (!modal.classList.contains('hidden')) {
                document.getElementById('aiResponse').classList.add('hidden');
                document.getElementById('customerServiceForm').reset();
            }
        }

        // Handle customer inquiry form submission
        async function handleCustomerInquiry(event) {
            event.preventDefault();
            
            const formData = new FormData(event.target);
            const data = {
                email: formData.get('email') || 'anonymous@example.com',
                subject: formData.get('subject'),
                message: formData.get('message')
            };
            
            // Show loading state
            const submitBtn = event.target.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating AI Response...';
            submitBtn.disabled = true;
            
            try {
                const response = await fetch('/api/customer-inquiry', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (response.ok) {
                    document.getElementById('responseText').textContent = result.ai_response;
                    document.getElementById('aiResponse').classList.remove('hidden');
                } else {
                    alert('Error: ' + result.error);
                }
            } catch (error) {
                console.error('Failed to submit inquiry:', error);
                alert('Failed to submit inquiry. Please try again.');
            } finally {
                // Restore button state
                submitBtn.innerHTML = originalText;
                submitBtn.disabled = false;
            }
        }

        // Chart initialization
        function initChart() {
            const ctx = document.getElementById('trendChart').getContext('2d');
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00'],
                    datasets: [{
                        label: 'Trending Activity',
                        data: [65, 89, 120, 145, 178, 201, 235],
                        borderColor: '#8b5cf6',
                        backgroundColor: 'rgba(139, 92, 246, 0.1)',
                        tension: 0.4,
                        fill: true
                    }, {
                        label: 'AI Predictions',
                        data: [70, 95, 125, 150, 180, 205, 240],
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.1)',
                        tension: 0.4,
                        fill: false,
                        borderDash: [5, 5]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: { color: '#94a3b8' }
                        }
                    },
                    scales: {
                        x: {
                            grid: { color: '#374151' },
                            ticks: { color: '#94a3b8' }
                        },
                        y: {
                            grid: { color: '#374151' },
                            ticks: { color: '#94a3b8' }
                        }
                    }
                }
            });
        }

        // Utility functions
        function formatNumber(num) {
            if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
            if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
            return num.toString();
        }

        function getPlatformIcon(platform) {
            const icons = {
                'twitter': 'fab fa-twitter',
                'tiktok': 'fab fa-tiktok',
                'youtube': 'fab fa-youtube',
                'reddit': 'fab fa-reddit',
                'instagram': 'fab fa-instagram'
            };
            return icons[platform.toLowerCase()] || 'fas fa-globe';
        }

        function getBadgeClass(status) {
            const classes = {
                'hot': 'badge-hot',
                'rising': 'badge-rising',
                'steady': 'badge-steady'
            };
            return classes[status] || 'badge-steady';
        }

        function getGrowthIcon(rate) {
            if (rate > 0) return 'fa-trending-up';
            if (rate < 0) return 'fa-trending-down';
            return 'fa-minus';
        }

        function getGrowthClass(rate) {
            if (rate > 0) return 'text-green-400';
            if (rate < 0) return 'text-red-400';
            return 'text-yellow-400';
        }

        function capitalizeFirst(str) {
            return str.charAt(0).toUpperCase() + str.slice(1);
        }

        function refreshTrends() {
            loadTrends();
            loadDashboardStats();
        }

        function toggleTheme() {
            const icon = document.getElementById('themeIcon');
            if (icon.classList.contains('fa-moon')) {
                icon.classList.remove('fa-moon');
                icon.classList.add('fa-sun');
            } else {
                icon.classList.remove('fa-sun');
                icon.classList.add('fa-moon');
            }
        }
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    print("🚀 Starting TrendScope AI - Powered Trend Tracker")
    print("🤖 AI Features: Fully integrated with OpenAI GPT-3.5 Turbo")
    print("📊 Features: Real-time trends, AI insights, automated customer service")
    print("🌐 Access the dashboard at: http://localhost:5000")
    print("-" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)