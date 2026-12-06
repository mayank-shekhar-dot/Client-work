import os
import json
import requests
import logging
from flask import Flask, render_template, request, jsonify, session, send_from_directory
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

# Mock book database with realistic data
BOOKS_DATABASE = [
    {
        "id": 1,
        "title": "The Seven Husbands of Evelyn Hugo",
        "author": "Taylor Jenkins Reid",
        "isbn": "9781501161933",
        "publication_year": 2017,
        "genre": ["Fiction", "Historical Fiction", "Romance"],
        "synopsis": "A reclusive Hollywood icon finally tells her story to a young journalist, revealing the price of fame and the power of ambition.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/71FTb9X6wsL.jpg",
        "pages": 400,
        "avg_rating": 4.6,
        "reading_time_hours": 8
    },
    {
        "id": 2,
        "title": "Atomic Habits",
        "author": "James Clear",
        "isbn": "9780735211292",
        "publication_year": 2018,
        "genre": ["Self-Help", "Psychology", "Productivity"],
        "synopsis": "An easy and proven way to build good habits and break bad ones through tiny changes that deliver remarkable results.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81wgcld4wxL.jpg",
        "pages": 320,
        "avg_rating": 4.7,
        "reading_time_hours": 6
    },
    {
        "id": 3,
        "title": "The Silent Patient",
        "author": "Alex Michaelides",
        "isbn": "9781250301697",
        "publication_year": 2019,
        "genre": ["Thriller", "Mystery", "Psychological Fiction"],
        "synopsis": "A woman's act of violence against her husband and her refusal to speak sends shockwaves through a psychotherapist's world.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/71V2V2RayBL.jpg",
        "pages": 336,
        "avg_rating": 4.2,
        "reading_time_hours": 7
    },
    {
        "id": 4,
        "title": "Educated",
        "author": "Tara Westover",
        "isbn": "9780399590504",
        "publication_year": 2018,
        "genre": ["Memoir", "Biography", "Education"],
        "synopsis": "A memoir about a young girl who, kept out of school, leaves her survivalist family and goes on to earn a PhD from Cambridge University.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81NbDNDmUYL.jpg",
        "pages": 334,
        "avg_rating": 4.5,
        "reading_time_hours": 7
    },
    {
        "id": 5,
        "title": "The Midnight Library",
        "author": "Matt Haig",
        "isbn": "9780525559474",
        "publication_year": 2020,
        "genre": ["Fiction", "Fantasy", "Philosophy"],
        "synopsis": "Between life and death there is a library, and within that library, the shelves go on forever. Every book provides a chance to try another life you could have lived.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81Zqj5OgSvL.jpg",
        "pages": 288,
        "avg_rating": 4.3,
        "reading_time_hours": 6
    },
    {
        "id": 6,
        "title": "Dune",
        "author": "Frank Herbert",
        "isbn": "9780441172719",
        "publication_year": 1965,
        "genre": ["Science Fiction", "Adventure", "Fantasy"],
        "synopsis": "Set on the desert planet Arrakis, this epic tale follows young Paul Atreides as he navigates political intrigue and mystical powers.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81zN7udGRUL.jpg",
        "pages": 688,
        "avg_rating": 4.4,
        "reading_time_hours": 14
    },
    {
        "id": 7,
        "title": "The Alchemist",
        "author": "Paulo Coelho",
        "isbn": "9780062315007",
        "publication_year": 1988,
        "genre": ["Fiction", "Philosophy", "Adventure"],
        "synopsis": "A young Andalusian shepherd travels from Spain to Egypt in search of treasure, discovering the most important treasure of all along the way.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/71aFt4+OTOL.jpg",
        "pages": 163,
        "avg_rating": 4.1,
        "reading_time_hours": 3
    },
    {
        "id": 8,
        "title": "Project Hail Mary",
        "author": "Andy Weir",
        "isbn": "9780593135204",
        "publication_year": 2021,
        "genre": ["Science Fiction", "Space", "Adventure"],
        "synopsis": "A lone astronaut must save humanity from extinction in this thrilling tale of science, friendship, and sacrifice.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81gGg6HYksL.jpg",
        "pages": 476,
        "avg_rating": 4.8,
        "reading_time_hours": 10
    },
    {
        "id": 9,
        "title": "Where the Crawdads Sing",
        "author": "Delia Owens",
        "isbn": "9780735219090",
        "publication_year": 2018,
        "genre": ["Fiction", "Mystery", "Literary Fiction"],
        "synopsis": "The story of Kya, the 'Marsh Girl' who raised herself in the dangerous marshlands of North Carolina and becomes the prime suspect in a murder case.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81iYjCUd7cL.jpg",
        "pages": 384,
        "avg_rating": 4.4,
        "reading_time_hours": 8
    },
    {
        "id": 10,
        "title": "Klara and the Sun",
        "author": "Kazuo Ishiguro",
        "isbn": "9780593318171",
        "publication_year": 2021,
        "genre": ["Fiction", "Science Fiction", "Literary Fiction"],
        "synopsis": "From the perspective of an artificial friend, this novel explores love, hope, and what it means to be human.",
        "cover_url": "https://images-na.ssl-images-amazon.com/images/I/81f7w8I-6LL.jpg",
        "pages": 303,
        "avg_rating": 4.2,
        "reading_time_hours": 6
    }
]

def get_ai_recommendation(user_query, user_preferences=None):
    """Get AI-powered book recommendations using Together AI"""
    if not TOGETHER_API_KEY:
        return {"error": "Together AI API key not configured"}
    
    # Build context for the AI
    context = f"User query: {user_query}\n"
    if user_preferences:
        context += f"User preferences: {json.dumps(user_preferences)}\n"
    
    # Available books context
    books_context = "Available books:\n"
    for book in BOOKS_DATABASE[:5]:  # Limit context size
        books_context += f"- {book['title']} by {book['author']} (Genres: {', '.join(book['genre'])})\n"
    
    prompt = f"""You are a book recommendation expert. Based on the user's query and available books, recommend the most suitable books.

{context}
{books_context}

Please recommend 1-3 books from the available list that best match the user's request. For each recommendation, explain why it's a good match. Respond in JSON format:

{{
    "recommendations": [
        {{
            "book_id": 1,
            "title": "Book Title",
            "reason": "Why this book matches the user's request"
        }}
    ]
}}"""

    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 500,
            "temperature": 0.7
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]
            
            # Try to parse JSON response
            try:
                return json.loads(ai_response)
            except json.JSONDecodeError:
                # Fallback: extract book IDs from text response
                recommended_books = []
                for book in BOOKS_DATABASE:
                    if book['title'].lower() in ai_response.lower() or book['author'].lower() in ai_response.lower():
                        recommended_books.append({
                            "book_id": book['id'],
                            "title": book['title'],
                            "reason": "AI recommended based on your preferences"
                        })
                        if len(recommended_books) >= 3:
                            break
                
                return {"recommendations": recommended_books}
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return {"error": "AI service temporarily unavailable"}
            
    except Exception as e:
        app.logger.error(f"AI recommendation error: {str(e)}")
        return {"error": "AI service temporarily unavailable"}

def get_ai_summary(book_id):
    """Generate AI summary for a book"""
    book = next((b for b in BOOKS_DATABASE if b['id'] == book_id), None)
    if not book:
        return {"error": "Book not found"}
    
    if not TOGETHER_API_KEY:
        return {"error": "Together AI API key not configured"}
    
    prompt = f"""Please provide a concise, engaging summary of the book "{book['title']}" by {book['author']}. 

Book details:
- Genre: {', '.join(book['genre'])}
- Publication year: {book['publication_year']}
- Synopsis: {book['synopsis']}

Provide a 2-3 sentence summary that captures the essence of the book and would help a reader decide if they want to read it."""

    try:
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200,
            "temperature": 0.5
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            summary = result["choices"][0]["message"]["content"].strip()
            return {"summary": summary}
        else:
            app.logger.error(f"Together AI API error: {response.status_code} - {response.text}")
            return {"error": "AI service temporarily unavailable"}
            
    except Exception as e:
        app.logger.error(f"AI summary error: {str(e)}")
        return {"error": "AI service temporarily unavailable"}

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/books')
def get_books():
    """Get all books"""
    return jsonify(BOOKS_DATABASE)

@app.route('/api/books/<int:book_id>')
def get_book(book_id):
    """Get specific book details"""
    book = next((b for b in BOOKS_DATABASE if b['id'] == book_id), None)
    if book:
        return jsonify(book)
    return jsonify({"error": "Book not found"}), 404

@app.route('/api/search')
def search_books():
    """Search books by title, author, or genre"""
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify([])
    
    results = []
    for book in BOOKS_DATABASE:
        if (query in book['title'].lower() or 
            query in book['author'].lower() or 
            any(query in genre.lower() for genre in book['genre'])):
            results.append(book)
    
    return jsonify(results)

@app.route('/api/recommend', methods=['POST'])
def get_recommendations():
    """Get AI-powered book recommendations"""
    data = request.get_json()
    user_query = data.get('query', '')
    user_preferences = data.get('preferences', {})
    
    if not user_query:
        return jsonify({"error": "Query is required"}), 400
    
    # Get AI recommendations
    ai_result = get_ai_recommendation(user_query, user_preferences)
    
    if "error" in ai_result:
        # Fallback to simple keyword matching
        query_lower = user_query.lower()
        fallback_results = []
        
        for book in BOOKS_DATABASE:
            score = 0
            if any(keyword in book['title'].lower() for keyword in query_lower.split()):
                score += 2
            if any(keyword in book['author'].lower() for keyword in query_lower.split()):
                score += 2
            if any(keyword in genre.lower() for genre in book['genre'] for keyword in query_lower.split()):
                score += 1
            
            if score > 0:
                fallback_results.append((book, score))
        
        # Sort by score and return top 3
        fallback_results.sort(key=lambda x: x[1], reverse=True)
        recommendations = []
        for book, _ in fallback_results[:3]:
            recommendations.append({
                "book_id": book['id'],
                "title": book['title'],
                "reason": "Matches your search criteria"
            })
        
        return jsonify({
            "recommendations": recommendations,
            "fallback": True
        })
    
    # Enrich recommendations with book details
    enriched_recommendations = []
    for rec in ai_result.get("recommendations", []):
        book = next((b for b in BOOKS_DATABASE if b['id'] == rec['book_id']), None)
        if book:
            enriched_rec = rec.copy()
            enriched_rec['book'] = book
            enriched_recommendations.append(enriched_rec)
    
    return jsonify({
        "recommendations": enriched_recommendations,
        "fallback": False
    })

@app.route('/api/books/<int:book_id>/summary')
def get_book_summary(book_id):
    """Get AI-generated book summary"""
    return jsonify(get_ai_summary(book_id))

@app.route('/api/mood-recommendations')
def mood_recommendations():
    """Get mood-based book recommendations"""
    mood = request.args.get('mood', '').lower()
    
    mood_mappings = {
        'relaxing': ['Fiction', 'Literary Fiction', 'Philosophy'],
        'exciting': ['Thriller', 'Adventure', 'Science Fiction'],
        'inspiring': ['Self-Help', 'Biography', 'Memoir'],
        'mysterious': ['Mystery', 'Thriller', 'Psychological Fiction'],
        'romantic': ['Romance', 'Historical Fiction'],
        'thoughtful': ['Philosophy', 'Literary Fiction', 'Science Fiction']
    }
    
    target_genres = mood_mappings.get(mood, [])
    if not target_genres:
        return jsonify([])
    
    recommendations = []
    for book in BOOKS_DATABASE:
        if any(genre in book['genre'] for genre in target_genres):
            recommendations.append(book)
    
    # Sort by rating and return top 5
    recommendations.sort(key=lambda x: x['avg_rating'], reverse=True)
    return jsonify(recommendations[:5])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
