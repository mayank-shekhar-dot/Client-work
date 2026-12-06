import os
import logging
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import requests
import json
from datetime import datetime
import random

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "your-secret-key-here")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def call_together_ai(prompt, system_message="You are a helpful AI assistant."):
    """Call Together AI API with error handling"""
    if not TOGETHER_API_KEY:
        logging.warning("TOGETHER_API_KEY not found in environment variables")
        return None
    
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 200,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content'].strip()
        else:
            logging.error(f"Unexpected API response format: {result}")
            return None
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Together AI API request failed: {e}")
        return None
    except json.JSONDecodeError as e:
        logging.error(f"Failed to parse Together AI API response: {e}")
        return None
    except Exception as e:
        logging.error(f"Unexpected error calling Together AI API: {e}")
        return None

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')
    

@app.route('/api/rewrite-task', methods=['POST'])
def rewrite_task():
    """Rewrite a task using AI to make it more actionable"""
    try:
        data = request.get_json()
        if not data or 'task' not in data:
            return jsonify({'error': 'Task text is required'}), 400
        
        original_task = data['task'].strip()
        if not original_task:
            return jsonify({'error': 'Task text cannot be empty'}), 400
        
        # Create prompt for task rewriting
        prompt = f"""
        Rewrite this vague task into a clear, actionable item:
        
        Original task: "{original_task}"
        
        Make it:
        - Specific and actionable
        - Clear about what needs to be done
        - Include measurable outcomes if possible
        - Keep it concise (under 100 characters)
        
        Rewritten task:
        """
        
        system_message = "You are a helpful teacher who explains concepts clearly and encourages learning. Always respond with simple, friendly, and easy-to-understand explanations, nothing else."
        
        ai_response = call_together_ai(prompt, system_message)
        
        if ai_response:
            # Clean up the response
            rewritten_task = ai_response.replace('"', '').replace('Rewritten task:', '').strip()
            
            # Fallback if AI response is too long or similar to original
            if len(rewritten_task) > 150 or rewritten_task.lower() == original_task.lower():
                rewritten_task = enhance_task_fallback(original_task)
            
            return jsonify({
                'rewritten_task': rewritten_task,
                'original_task': original_task
            })
        else:
            # Fallback enhancement when AI is not available
            enhanced_task = enhance_task_fallback(original_task)
            return jsonify({
                'rewritten_task': enhanced_task,
                'original_task': original_task
            })
    
    except Exception as e:
        logging.error(f"Error in rewrite_task: {e}")
        return jsonify({'error': 'Failed to rewrite task'}), 500

def enhance_task_fallback(task):
    """Fallback task enhancement when AI is not available"""
    task = task.strip()
    
    # Add action words if missing
    action_words = ['complete', 'finish', 'review', 'prepare', 'organize', 'plan', 'create', 'update']
    if not any(word in task.lower() for word in action_words):
        if 'meeting' in task.lower():
            task = f"Prepare for {task}"
        elif 'email' in task.lower():
            task = f"Send {task}"
        elif 'report' in task.lower():
            task = f"Complete {task}"
        else:
            task = f"Complete: {task}"
    
    # Add specificity
    if len(task) < 20:
        if 'call' in task.lower():
            task += " and follow up with summary"
        elif 'meeting' in task.lower():
            task += " with agenda and notes"
        elif 'email' in task.lower():
            task += " with clear action items"
    
    return task[:100]  # Keep it under 100 characters

@app.route('/api/suggest-priority', methods=['POST'])
def suggest_priority():
    """Suggest task priority using AI based on deadline and content"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Task data is required'}), 400
        
        task_title = data.get('title', '')
        due_date = data.get('dueDate', '')
        category = data.get('category', 'personal')
        
        # Calculate time-based priority
        priority = 'medium'
        reason = 'Standard priority assigned'
        
        if due_date:
            try:
                due_datetime = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                now = datetime.now()
                time_diff = (due_datetime - now).total_seconds() / 3600  # hours
                
                if time_diff <= 24:
                    priority = 'high'
                    reason = 'Due within 24 hours'
                elif time_diff <= 72:
                    priority = 'medium'
                    reason = 'Due within 3 days'
                else:
                    priority = 'low'
                    reason = 'Due in more than 3 days'
            except ValueError:
                logging.error(f"Invalid date format: {due_date}")
        
        # Use AI to analyze task content for priority
        if TOGETHER_API_KEY and task_title:
            prompt = f"""
            Analyze this task and suggest priority level (high/medium/low):
            
            Task: "{task_title}"
            Category: {category}
            Due date: {due_date if due_date else 'No due date'}
            
            Consider:
            - Urgency and importance
            - Category context (work tasks might be higher priority)
            - Keywords indicating priority (urgent, asap, deadline, etc.)
            
            Respond with just: priority_level:reason
            Example: high:Contains urgent deadline keyword
            """
            
            system_message = "You are a productivity expert who analyzes tasks to suggest appropriate priority levels."
            ai_response = call_together_ai(prompt, system_message)
            
            if ai_response and ':' in ai_response:
                try:
                    ai_priority, ai_reason = ai_response.split(':', 1)
                    ai_priority = ai_priority.strip().lower()
                    if ai_priority in ['high', 'medium', 'low']:
                        priority = ai_priority
                        reason = ai_reason.strip()
                except ValueError:
                    pass
        
        # Category-based adjustments
        if category == 'work' and priority == 'low':
            priority = 'medium'
            reason += ' (adjusted up for work category)'
        
        return jsonify({
            'priority': priority,
            'reason': reason
        })
    
    except Exception as e:
        logging.error(f"Error in suggest_priority: {e}")
        return jsonify({
            'priority': 'medium',
            'reason': 'Default priority due to processing error'
        }), 200

@app.route('/api/motivational-quote', methods=['GET'])
def get_motivational_quote():
    """Get a motivational quote using AI or fallback to predefined quotes"""
    try:
        if TOGETHER_API_KEY:
            prompt = """
            Generate a short, inspirational quote about productivity, success, or personal growth.
            The quote should be:
            - Motivating and positive
            - Under 150 characters
            - Original or well-known
            - Relevant to daily productivity
            
            Just return the quote without quotation marks or attribution.
            """
            
            system_message = "You are an inspirational coach who provides motivating quotes to boost productivity."
            ai_response = call_together_ai(prompt, system_message)
            
            if ai_response and len(ai_response) <= 200:
                return jsonify({'quote': ai_response})
        
        # Fallback quotes
        fallback_quotes = [
            "The secret of getting ahead is getting started. - Mark Twain",
            "Success is not final, failure is not fatal: it is the courage to continue that counts. - Winston Churchill",
            "The way to get started is to quit talking and begin doing. - Walt Disney",
            "Innovation distinguishes between a leader and a follower. - Steve Jobs",
            "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
            "It is during our darkest moments that we must focus to see the light. - Aristotle",
            "Believe you can and you're halfway there. - Theodore Roosevelt",
            "Your time is limited, don't waste it living someone else's life. - Steve Jobs",
            "The only way to do great work is to love what you do. - Steve Jobs",
            "Success is walking from failure to failure with no loss of enthusiasm. - Winston Churchill"
        ]
        
        quote = random.choice(fallback_quotes)
        return jsonify({'quote': quote})
    
    except Exception as e:
        logging.error(f"Error in get_motivational_quote: {e}")
        return jsonify({
            'quote': 'Every day is a new opportunity to improve yourself. Keep going!'
        })

@app.route('/api/group-tasks', methods=['POST'])
def group_tasks():
    """Group similar tasks using AI"""
    try:
        data = request.get_json()
        if not data or 'tasks' not in data:
            return jsonify({'error': 'Tasks array is required'}), 400
        
        tasks = data['tasks']
        if len(tasks) < 2:
            return jsonify({'groups': [{'name': 'All Tasks', 'tasks': tasks}]})
        
        if TOGETHER_API_KEY:
            task_list = '\n'.join([f"- {task['title']}" for task in tasks])
            
            prompt = f"""
            Group these tasks into logical categories or projects:
            
            {task_list}
            
            Create groups that make sense based on:
            - Similar themes or projects
            - Related activities
            - Common goals
            
            Format your response as:
            Group1: Task1, Task2
            Group2: Task3, Task4
            
            Group names should be descriptive (max 20 characters).
            """
            
            system_message = "You are a productivity expert who helps organize tasks into logical groups."
            ai_response = call_together_ai(prompt, system_message)
            
            if ai_response:
                groups = parse_task_groups(ai_response, tasks)
                if groups:
                    return jsonify({'groups': groups})
        
        # Fallback grouping by category
        groups = {}
        for task in tasks:
            category = task.get('category', 'Other')
            if category not in groups:
                groups[category] = []
            groups[category].append(task)
        
        result = [{'name': name.title(), 'tasks': task_list} for name, task_list in groups.items()]
        return jsonify({'groups': result})
    
    except Exception as e:
        logging.error(f"Error in group_tasks: {e}")
        return jsonify({'error': 'Failed to group tasks'}), 500

def parse_task_groups(ai_response, tasks):
    """Parse AI response into task groups"""
    try:
        groups = []
        lines = ai_response.strip().split('\n')
        
        for line in lines:
            if ':' in line:
                group_name, task_names = line.split(':', 1)
                group_name = group_name.strip()
                
                group_tasks = []
                for task in tasks:
                    if any(name.strip().lower() in task['title'].lower() 
                          for name in task_names.split(',')):
                        group_tasks.append(task)
                
                if group_tasks:
                    groups.append({
                        'name': group_name,
                        'tasks': group_tasks
                    })
        
        return groups if groups else None
    except Exception as e:
        logging.error(f"Error parsing task groups: {e}")
        return None

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'ai_available': bool(TOGETHER_API_KEY)
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    logging.info(f"Starting DailyTasker server on port {port}")
    logging.info(f"AI features {'enabled' if TOGETHER_API_KEY else 'disabled'}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
