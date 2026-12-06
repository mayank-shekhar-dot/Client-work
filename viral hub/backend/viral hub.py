#!/usr/bin/env python3
"""
Viral Challenge Hub - Backend Server
A complete viral challenge platform backend serving the HTML frontend.
"""

import os
from flask import Flask, render_template

# The templates folder is one level above backend, so specify relative path accordingly
template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates'))

app = Flask(__name__, template_folder=template_dir)

# Debug prints to verify folder and files
print("Current working directory:", os.getcwd())
print("Script location:", os.path.dirname(os.path.abspath(__file__)))
print("Templates folder:", template_dir)
try:
    print("Files in templates:", os.listdir(template_dir))
except Exception as e:
    print("Error accessing templates folder:", e)

@app.route('/')
def home():
    return render_template('viral hub.html')

if __name__ == '__main__':
    print("🚀 Viral Challenge Hub server running on http://localhost:8000")
    app.run(debug=True, port=8000)




class ChallengeData:
    """In-memory data storage for challenges, users, and submissions"""
    
    def __init__(self):
        self.users = {}
        self.challenges = {}
        self.submissions = {}
        self.comments = {}
        self.likes = {}
        
        # Auto-incrementing IDs
        self.next_user_id = 1
        self.next_challenge_id = 1
        self.next_submission_id = 1
        self.next_comment_id = 1
        self.next_like_id = 1
        
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """Initialize with sample data"""
        
        # Sample users
        sample_users = [
            {"username": "alex_thompson", "email": "alex@example.com", "avatar": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&h=150&fit=crop&crop=face", "points": 2847, "completed_challenges": 47},
            {"username": "sarah_chen", "email": "sarah@example.com", "avatar": "https://images.unsplash.com/photo-1494790108755-2616b612b2c5?w=150&h=150&fit=crop&crop=face", "points": 2654, "completed_challenges": 42},
            {"username": "mike_rodriguez", "email": "mike@example.com", "avatar": "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&h=150&fit=crop&crop=face", "points": 2421, "completed_challenges": 38},
            {"username": "emma_wilson", "email": "emma@example.com", "avatar": "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=150&h=150&fit=crop&crop=face", "points": 1890, "completed_challenges": 32},
            {"username": "ryan_davis", "email": "ryan@example.com", "avatar": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150&h=150&fit=crop&crop=face", "points": 1756, "completed_challenges": 28},
        ]
        
        for user_data in sample_users:
            user_id = self.next_user_id
            self.users[user_id] = {
                "id": user_id,
                "created_at": datetime.now().isoformat(),
                **user_data
            }
            self.next_user_id += 1
        
        # Sample challenges
        sample_challenges = [
            {
                "title": "Viral Dance Fusion",
                "description": "Mix your favorite dance moves and create the ultimate fusion routine that'll break the internet!",
                "instructions": "Create a 30-60 second dance video combining at least 3 different dance styles. Be creative and show your personality!",
                "category": "Dance",
                "difficulty": "medium",
                "status": "trending",
                "duration": "2:30",
                "media_type": "video",
                "image_url": "https://images.unsplash.com/photo-1547036967-23d11aacaee0?w=800&h=600&fit=crop",
                "participants": 47200,
                "views": 2100000,
                "created_by": 1
            },
            {
                "title": "60-Second Comedy Gold",
                "description": "Create the funniest 60-second skit that will have everyone rolling on the floor laughing!",
                "instructions": "Film a comedy skit that's exactly 60 seconds long. Can be solo or with friends. Make it original and hilarious!",
                "category": "Comedy",
                "difficulty": "easy",
                "status": "hot",
                "duration": "1:45",
                "media_type": "video",
                "image_url": "https://images.unsplash.com/photo-1513475382585-d06e58bcb0e0?w=800&h=600&fit=crop",
                "participants": 28900,
                "views": 1800000,
                "created_by": 2
            },
            {
                "title": "30-Day Fitness Transform",
                "description": "Document your incredible fitness journey and inspire others with your transformation story!",
                "instructions": "Create a before/after transformation video showing your 30-day fitness journey. Include workout clips and progress updates.",
                "category": "Fitness",
                "difficulty": "hard",
                "status": "new",
                "duration": "3:15",
                "media_type": "video",
                "image_url": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=800&h=600&fit=crop",
                "participants": 15700,
                "views": 890000,
                "created_by": 3
            },
            {
                "title": "Art in 10 Minutes",
                "description": "Create a masterpiece in just 10 minutes using any medium. Show us your lightning-fast creativity!",
                "instructions": "Record yourself creating an artwork in 10 minutes or less. Any medium allowed - digital, traditional, sculpture, etc.",
                "category": "Art",
                "difficulty": "medium",
                "status": "trending",
                "duration": "Photo",
                "media_type": "photo",
                "image_url": "https://images.unsplash.com/photo-1541961017774-22349e4a1262?w=800&h=600&fit=crop",
                "participants": 34500,
                "views": 1200000,
                "created_by": 4
            },
            {
                "title": "5-Ingredient Magic",
                "description": "Create an amazing dish using only 5 ingredients. Prove that less is truly more in the kitchen!",
                "instructions": "Cook a delicious meal using exactly 5 ingredients. Film the process and show the final result.",
                "category": "Cooking",
                "difficulty": "easy",
                "status": "hot",
                "duration": "5:00",
                "media_type": "video",
                "image_url": "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=800&h=600&fit=crop",
                "participants": 22100,
                "views": 760000,
                "created_by": 5
            },
            {
                "title": "Beat Drop Remix",
                "description": "Create your own remix of trending songs and show off your music production skills!",
                "instructions": "Remix a popular song and create a unique version. Upload your audio creation and show your process.",
                "category": "Music",
                "difficulty": "medium",
                "status": "new",
                "duration": "Audio",
                "media_type": "audio",
                "image_url": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=800&h=600&fit=crop",
                "participants": 18300,
                "views": 630000,
                "created_by": 1
            }
        ]
        
        for challenge_data in sample_challenges:
            challenge_id = self.next_challenge_id
            self.challenges[challenge_id] = {
                "id": challenge_id,
                "created_at": datetime.now().isoformat(),
                **challenge_data
            }
            self.next_challenge_id += 1
        
        # Sample submissions
        sample_submissions = [
            {
                "challenge_id": 1,
                "user_id": 4,
                "title": "My Epic Dance Fusion",
                "description": "Combined hip-hop, ballet, and breakdancing!",
                "file_url": "https://images.unsplash.com/photo-1516280440614-37939bbacd81?w=400&h=300&fit=crop",
                "media_type": "video",
                "likes": 247,
                "views": 2100
            },
            {
                "challenge_id": 2,
                "user_id": 5,
                "title": "Office Comedy Chaos",
                "description": "Working from home struggles",
                "file_url": "https://images.unsplash.com/photo-1551698618-1dfe5d97d256?w=400&h=300&fit=crop",
                "media_type": "video",
                "likes": 189,
                "views": 1800
            },
            {
                "challenge_id": 4,
                "user_id": 2,
                "title": "Speed Painting Challenge",
                "description": "Watercolor landscape in 10 minutes",
                "file_url": "https://images.unsplash.com/photo-1540479859555-17af45c78602?w=400&h=300&fit=crop",
                "media_type": "photo",
                "likes": 324,
                "views": 2700
            }
        ]
        
        for submission_data in sample_submissions:
            submission_id = self.next_submission_id
            self.submissions[submission_id] = {
                "id": submission_id,
                "created_at": datetime.now().isoformat(),
                **submission_data
            }
            self.next_submission_id += 1

# Global data instance
data_store = ChallengeData()

class ViralHubHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the Viral Challenge Hub"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/' or path == '/index.html':
            self._serve_html()
        elif path == '/api/challenges':
            self._serve_challenges()
        elif path == '/api/users':
            self._serve_users()
        elif path == '/api/submissions':
            self._serve_submissions()
        elif path == '/api/stats':
            self._serve_stats()
        elif path.startswith('/api/challenges/') and path.endswith('/submissions'):
            challenge_id = int(path.split('/')[3])
            self._serve_challenge_submissions(challenge_id)
        elif path.startswith('/api/challenges/'):
            challenge_id = int(path.split('/')[3])
            self._serve_challenge(challenge_id)
        elif path.startswith('/api/users/'):
            user_id = int(path.split('/')[3])
            self._serve_user(user_id)
        else:
            self._send_404()
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/api/submissions':
            self._create_submission()
        elif path == '/api/challenges':
            self._create_challenge()
        else:
            self._send_404()
    
    def _serve_html(self):
        """Serve the main HTML file"""
        try:
            with open('viral_hub.html', 'r', encoding='utf-8') as file:
                html_content = file.read()
            
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html_content.encode('utf-8'))
        except FileNotFoundError:
            self._send_error(500, "HTML file not found")
    
    def _serve_challenges(self):
        """Serve challenges data"""
        challenges = list(data_store.challenges.values())
        challenges.sort(key=lambda x: x['views'], reverse=True)
        self._send_json(challenges)
    
    def _serve_challenge(self, challenge_id):
        """Serve a specific challenge"""
        if challenge_id in data_store.challenges:
            challenge = data_store.challenges[challenge_id]
            # Increment views
            challenge['views'] += 1
            self._send_json(challenge)
        else:
            self._send_404()
    
    def _serve_challenge_submissions(self, challenge_id):
        """Serve submissions for a specific challenge"""
        submissions = []
        for submission in data_store.submissions.values():
            if submission['challenge_id'] == challenge_id:
                # Add user data
                user = data_store.users.get(submission['user_id'], {})
                submission_with_user = {**submission, 'user': user}
                submissions.append(submission_with_user)
        
        submissions.sort(key=lambda x: x['created_at'], reverse=True)
        self._send_json(submissions)
    
    def _serve_users(self):
        """Serve users data (leaderboard)"""
        users = list(data_store.users.values())
        users.sort(key=lambda x: x['points'], reverse=True)
        self._send_json(users)
    
    def _serve_user(self, user_id):
        """Serve a specific user"""
        if user_id in data_store.users:
            user = data_store.users[user_id]
            self._send_json(user)
        else:
            self._send_404()
    
    def _serve_submissions(self):
        """Serve recent submissions"""
        submissions = []
        for submission in data_store.submissions.values():
            # Add user and challenge data
            user = data_store.users.get(submission['user_id'], {})
            challenge = data_store.challenges.get(submission['challenge_id'], {})
            submission_with_data = {
                **submission, 
                'user': user,
                'challenge': challenge
            }
            submissions.append(submission_with_data)
        
        submissions.sort(key=lambda x: x['created_at'], reverse=True)
        self._send_json(submissions[:6])  # Return latest 6
    
    def _serve_stats(self):
        """Serve platform statistics"""
        stats = {
            "total_challenges": len(data_store.challenges),
            "total_users": len(data_store.users),
            "total_submissions": len(data_store.submissions)
        }
        self._send_json(stats)
    
    def _create_submission(self):
        """Create a new submission"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            submission_id = data_store.next_submission_id
            submission = {
                "id": submission_id,
                "challenge_id": data['challenge_id'],
                "user_id": data['user_id'],
                "title": data['title'],
                "description": data.get('description', ''),
                "file_url": data['file_url'],
                "media_type": data['media_type'],
                "likes": 0,
                "views": 0,
                "created_at": datetime.now().isoformat()
            }
            
            data_store.submissions[submission_id] = submission
            data_store.next_submission_id += 1
            
            # Increment challenge participants
            if data['challenge_id'] in data_store.challenges:
                data_store.challenges[data['challenge_id']]['participants'] += 1
            
            self._send_json(submission, 201)
            
        except Exception as e:
            self._send_error(400, str(e))
    
    def _create_challenge(self):
        """Create a new challenge"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            challenge_id = data_store.next_challenge_id
            challenge = {
                "id": challenge_id,
                "title": data['title'],
                "description": data['description'],
                "instructions": data['instructions'],
                "category": data['category'],
                "difficulty": data['difficulty'],
                "status": data.get('status', 'new'),
                "duration": data.get('duration', ''),
                "media_type": data['media_type'],
                "image_url": data['image_url'],
                "participants": 0,
                "views": 0,
                "created_by": data['created_by'],
                "created_at": datetime.now().isoformat()
            }
            
            data_store.challenges[challenge_id] = challenge
            data_store.next_challenge_id += 1
            
            self._send_json(challenge, 201)
            
        except Exception as e:
            self._send_error(400, str(e))
    
    def _send_json(self, data, status_code=200):
        """Send JSON response"""
        json_data = json.dumps(data, indent=2)
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json_data.encode('utf-8'))
    
    def _send_404(self):
        """Send 404 response"""
        self.send_response(404)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Not Found')
    
    def _send_error(self, status_code, message):
        """Send error response"""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        error_data = json.dumps({"error": message})
        self.wfile.write(error_data.encode('utf-8'))
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {format % args}")

def run_server(port=8000):
    """Run the HTTP server"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, ViralHubHandler)
    print(f"🚀 Viral Challenge Hub server running on http://localhost:{port}")
    print("📂 Serving viral_hub.html and API endpoints")
    print("🔥 Ready for viral challenges!")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        httpd.shutdown()

if __name__ == '__main__':
    run_server()