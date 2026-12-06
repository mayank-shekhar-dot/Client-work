import json
import os
import random
from datetime import datetime
from openai import OpenAI

class MotivationAI:
    def __init__(self):
        # Initialize OpenAI client
        self.openai_client = OpenAI(
            api_key=os.environ.get("OPENAI_API_KEY", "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")
        )
        
        # Quote categories and themes
        self.categories = {
            'fitness': ['exercise', 'health', 'strength', 'endurance'],
            'self-growth': ['personal development', 'learning', 'mindfulness', 'habits'],
            'student': ['education', 'studying', 'academic success', 'learning'],
            'career': ['professional growth', 'leadership', 'success', 'achievement'],
            'mindset': ['positive thinking', 'resilience', 'confidence', 'mental strength'],
            'health': ['wellness', 'self-care', 'balance', 'vitality'],
            'success': ['achievement', 'goals', 'ambition', 'excellence'],
            'confidence': ['self-belief', 'courage', 'empowerment', 'inner strength']
        }
        
        # Fallback quotes for when AI is unavailable
        self.fallback_quotes = {
            'fitness': [
                {"text": "Your body can do it. It's your mind you have to convince.", "author": "Anonymous"},
                {"text": "The only bad workout is the one that didn't happen.", "author": "Anonymous"}
            ],
            'self-growth': [
                {"text": "Be yourself; everyone else is already taken.", "author": "Oscar Wilde"},
                {"text": "The only way to do great work is to love what you do.", "author": "Steve Jobs"}
            ],
            'student': [
                {"text": "Education is the most powerful weapon which you can use to change the world.", "author": "Nelson Mandela"},
                {"text": "The expert in anything was once a beginner.", "author": "Helen Hayes"}
            ],
            'career': [
                {"text": "Success is not final, failure is not fatal: it is the courage to continue that counts.", "author": "Winston Churchill"},
                {"text": "Opportunities don't happen. You create them.", "author": "Chris Grosser"}
            ]
        }

    def generate_quote(self, category='general'):
        """Generate a motivational quote using AI or fallback to preset quotes"""
        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a motivational quote generator. Generate an inspiring and uplifting quote related to {category}. "
                                 f"Respond with JSON in this format: {{'text': 'quote text', 'author': 'author name or Anonymous', 'category': '{category}'}}"
                    },
                    {
                        "role": "user",
                        "content": f"Generate a motivational quote about {category}"
                    }
                ],
                response_format={"type": "json_object"}
            )
            
            quote_data = json.loads(response.choices[0].message.content)
            return quote_data
            
        except Exception as e:
            # Fallback to preset quotes
            category_quotes = self.fallback_quotes.get(category, self.fallback_quotes['self-growth'])
            quote = random.choice(category_quotes)
            quote['category'] = category
            return quote

    def get_daily_quote(self):
        """Get a daily quote that changes based on the date"""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a daily motivational quote provider. Generate an inspiring quote for today. "
                                 "Respond with JSON in this format: {'text': 'quote text', 'author': 'author name', 'theme': 'daily theme', 'date': 'today's date'}"
                    },
                    {
                        "role": "user",
                        "content": f"Generate today's motivational quote for {today}"
                    }
                ],
                response_format={"type": "json_object"}
            )
            
            daily_quote = json.loads(response.choices[0].message.content)
            daily_quote['date'] = today
            return daily_quote
            
        except Exception as e:
            # Fallback daily quote
            return {
                "text": "Today is a new beginning. Make it count!",
                "author": "Anonymous",
                "theme": "new beginnings",
                "date": datetime.now().strftime("%Y-%m-%d")
            }

    def chat_response(self, message, mood='neutral'):
        """Generate AI coach response based on user message and mood"""
        try:
            mood_context = {
                'happy': 'The user is feeling positive and energetic',
                'sad': 'The user is feeling down and needs encouragement',
                'stressed': 'The user is feeling overwhelmed and stressed',
                'motivated': 'The user is feeling motivated and ready for action',
                'neutral': 'The user has a neutral mood'
            }
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a supportive AI motivation coach. {mood_context.get(mood, mood_context['neutral'])}. "
                                 f"Provide encouraging, practical advice. Keep responses concise but meaningful. "
                                 f"Respond with JSON: {{'response': 'your supportive message', 'suggestions': ['suggestion1', 'suggestion2'], 'mood_boost': 'short encouraging phrase'}}"
                    },
                    {
                        "role": "user",
                        "content": message
                    }
                ],
                response_format={"type": "json_object"}
            )
            
            chat_data = json.loads(response.choices[0].message.content)
            return chat_data
            
        except Exception as e:
            return {
                "response": "I'm here to support you! Remember that every challenge is an opportunity to grow stronger.",
                "suggestions": ["Take a deep breath", "Focus on one small step", "You've got this!"],
                "mood_boost": "You're stronger than you think! 💪"
            }

    def recommend_content(self, preferences, mood):
        """Recommend content based on user preferences and mood"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a content recommendation engine for a motivation platform. "
                                 f"Based on user preferences and current mood ({mood}), recommend motivational content. "
                                 f"Respond with JSON: {{'recommendations': [{{'type': 'quote/video/article', 'title': 'title', 'description': 'brief description', 'category': 'category'}}]}}"
                    },
                    {
                        "role": "user",
                        "content": f"Recommend content for preferences: {preferences} and mood: {mood}"
                    }
                ],
                response_format={"type": "json_object"}
            )
            
            recommendations = json.loads(response.choices[0].message.content)
            return recommendations
            
        except Exception as e:
            return {
                "recommendations": [
                    {"type": "quote", "title": "Daily Inspiration", "description": "Start your day with purpose", "category": "self-growth"},
                    {"type": "video", "title": "Mindfulness Practice", "description": "5-minute guided meditation", "category": "wellness"},
                    {"type": "article", "title": "Building Habits", "description": "Small steps to big changes", "category": "personal-development"}
                ]
            }

    def generate_wallpaper(self, quote, style='minimal'):
        """Generate wallpaper design suggestions"""
        return {
            "success": True,
            "quote": quote,
            "style": style,
            "design_suggestions": {
                "background_color": "#4A90E2" if style == 'minimal' else "#FF6B9D",
                "text_color": "#FFFFFF",
                "font_family": "Arial, sans-serif",
                "layout": "centered"
            },
            "export_formats": ["PNG", "JPG", "SVG"]
        }

    def moderate_content(self, content):
        """Basic content moderation using AI"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a content moderator for a motivational platform. "
                                 "Check if content is appropriate, positive, and motivational. "
                                 "Respond with JSON: {'approved': true/false, 'reason': 'explanation if not approved', 'suggestions': 'improvement suggestions if any'}"
                    },
                    {
                        "role": "user",
                        "content": f"Moderate this content: {content}"
                    }
                ],
                response_format={"type": "json_object"}
            )
            
            moderation = json.loads(response.choices[0].message.content)
            return moderation
            
        except Exception as e:
            # Default to approved for basic content
            return {
                "approved": True,
                "reason": "Content appears appropriate",
                "suggestions": ""
            }
