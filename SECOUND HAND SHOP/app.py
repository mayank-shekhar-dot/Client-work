import os
import json
import logging
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, render_template, abort

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# Sample product data - 50+ items across multiple categories
PRODUCTS = [
    # Fruits
    {"id": 1, "name": "Fresh Bananas", "price": 2.99, "category": "Fruits", "stock": 50, "image": "https://pixabay.com/get/gdc4819db28da5aba030eaf51173464d9ded85914b71ea41f5655639a1b95eb3c2094f58361daa39215fadc5fa9663bea3b01634f47ee95b0bb8bfcd2d5e7f1cc_1280.jpg", "description": "Fresh yellow bananas, perfect for smoothies"},
    {"id": 2, "name": "Red Apples", "price": 3.49, "category": "Fruits", "stock": 40, "image": "https://pixabay.com/get/g115f12ee01ba7021a1fca86c0045595466d5f21068d07a976b1deb7d36a0dc08d114628000d9f739f4f49edc1a10e0b6d1890ec7353cd463f06bef32dae17a0a_1280.jpg", "description": "Crisp and sweet red apples"},
    {"id": 3, "name": "Fresh Oranges", "price": 4.29, "category": "Fruits", "stock": 35, "image": "https://pixabay.com/get/g98173a3e31121028e99d0b404f16ac1bd969c2955a5e4a78142447eeb838adbfd858cc2ec4c32da42b2b6dfdcab5fb7d449fdd860b56fdee4323970ff848feec_1280.jpg", "description": "Juicy Valencia oranges"},
    {"id": 4, "name": "Strawberries", "price": 5.99, "category": "Fruits", "stock": 25, "image": "https://pixabay.com/get/g447d355f1fccf190dcf6b16c938bf43f94237fd0c7c1fdf3409457559fecd3eee5cb2c876fd82b07bd7d7bb1b0145b023af62eb912eb92933ff5bd2f07b73f95_1280.jpg", "description": "Fresh organic strawberries"},
    {"id": 5, "name": "Grapes", "price": 4.99, "category": "Fruits", "stock": 30, "image": "https://pixabay.com/get/g51aba40694f20ce9c58202c1d814d03e63b7f197e343228a27ea111178060109b530f7ca261c6094db640cc44bdd5ef8bdf4be0225a3c4afc94753de0f9a174d_1280.jpg", "description": "Sweet green grapes"},
    {"id": 6, "name": "Pineapple", "price": 6.49, "category": "Fruits", "stock": 20, "image": "https://pixabay.com/get/g925d0ef34364390f29e7ca51a098b6c2a14a1ba94cdca79fb6e7e8f36c1fcc18e16efc90abc7b9f811298774dcdfea7fbe9f8518037c1d78e07eb22b0a3b2ebd_1280.jpg", "description": "Tropical sweet pineapple"},
    {"id": 7, "name": "Mangoes", "price": 5.49, "category": "Fruits", "stock": 28, "image": "https://pixabay.com/get/ga67fb4c0b7dddd0ea6f2391d845c8da746fc6ffeb4a0a9e3f3d99669f71cbbcf77b3d9db1b66c95b08e2321e7bb45c736a61db3ea850bdf1f1379c6336f3a17b_1280.jpg", "description": "Ripe and juicy mangoes"},
    {"id": 8, "name": "Avocados", "price": 7.99, "category": "Fruits", "stock": 22, "image": "https://pixabay.com/get/g1ab90d48c570c09653f6135a50fd427ded0644fc2c03971713f056359394d8b2e372048fa4564ca073da3da08ee64d5a_1280.jpg", "description": "Creamy Hass avocados"},
    
    # Vegetables
    {"id": 9, "name": "Fresh Carrots", "price": 1.99, "category": "Vegetables", "stock": 45, "image": "https://pixabay.com/get/gdc4819db28da5aba030eaf51173464d9ded85914b71ea41f5655639a1b95eb3c2094f58361daa39215fadc5fa9663bea3b01634f47ee95b0bb8bfcd2d5e7f1cc_1280.jpg", "description": "Organic baby carrots"},
    {"id": 10, "name": "Broccoli", "price": 3.29, "category": "Vegetables", "stock": 33, "image": "https://pixabay.com/get/g115f12ee01ba7021a1fca86c0045595466d5f21068d07a976b1deb7d36a0dc08d114628000d9f739f4f49edc1a10e0b6d1890ec7353cd463f06bef32dae17a0a_1280.jpg", "description": "Fresh green broccoli crowns"},
    {"id": 11, "name": "Bell Peppers", "price": 4.49, "category": "Vegetables", "stock": 38, "image": "https://pixabay.com/get/g98173a3e31121028e99d0b404f16ac1bd969c2955a5e4a78142447eeb838adbfd858cc2ec4c32da42b2b6dfdcab5fb7d449fdd860b56fdee4323970ff848feec_1280.jpg", "description": "Colorful bell pepper mix"},
    {"id": 12, "name": "Spinach", "price": 2.79, "category": "Vegetables", "stock": 42, "image": "https://pixabay.com/get/g447d355f1fccf190dcf6b16c938bf43f94237fd0c7c1fdf3409457559fecd3eee5cb2c876fd82b07bd7d7bb1b0145b023af62eb912eb92933ff5bd2f07b73f95_1280.jpg", "description": "Baby spinach leaves"},
    {"id": 13, "name": "Tomatoes", "price": 3.99, "category": "Vegetables", "stock": 50, "image": "https://pixabay.com/get/g51aba40694f20ce9c58202c1d814d03e63b7f197e343228a27ea111178060109b530f7ca261c6094db640cc44bdd5ef8bdf4be0225a3c4afc94753de0f9a174d_1280.jpg", "description": "Vine-ripened tomatoes"},
    {"id": 14, "name": "Onions", "price": 2.49, "category": "Vegetables", "stock": 60, "image": "https://pixabay.com/get/g925d0ef34364390f29e7ca51a098b6c2a14a1ba94cdca79fb6e7e8f36c1fcc18e16efc90abc7b9f811298774dcdfea7fbe9f8518037c1d78e07eb22b0a3b2ebd_1280.jpg", "description": "Yellow cooking onions"},
    {"id": 15, "name": "Potatoes", "price": 3.49, "category": "Vegetables", "stock": 55, "image": "https://pixabay.com/get/ga67fb4c0b7dddd0ea6f2391d845c8da746fc6ffeb4a0a9e3f3d99669f71cbbcf77b3d9db1b66c95b08e2321e7bb45c736a61db3ea850bdf1f1379c6336f3a17b_1280.jpg", "description": "Russet baking potatoes"},
    
    # Snacks
    {"id": 16, "name": "Potato Chips", "price": 3.99, "category": "Snacks", "stock": 75, "image": "https://pixabay.com/get/gaacd38b39f261a554813119ecc413a70430c035500fa4efd9ac8a81ad657c54a78d50e14e20853980d2d39719a85a4d301f7fd8a381aa14527e8abeba7373cc5_1280.jpg", "description": "Crispy salted potato chips"},
    {"id": 17, "name": "Chocolate Cookies", "price": 4.49, "category": "Snacks", "stock": 45, "image": "https://pixabay.com/get/gdb454aa4e26d1da2c08a2b70697cb9cf0dc9b7b20ce9809dffb0925bd91def880e593f3bd04a023a02b432074c9977faa2c5f8fb2b0c078759c779741909d97f_1280.jpg", "description": "Double chocolate chip cookies"},
    {"id": 18, "name": "Mixed Nuts", "price": 8.99, "category": "Snacks", "stock": 30, "image": "https://pixabay.com/get/g82976eefe07100c227ff9d27f6f90c91e331147879c88bbd7a33b8cb55bd860d4773505cd37714e9c63927b401e07e536d633e96c25860870bcbfa0962b868dd_1280.jpg", "description": "Premium mixed nuts"},
    {"id": 19, "name": "Granola Bars", "price": 5.49, "category": "Snacks", "stock": 40, "image": "https://pixabay.com/get/g17251905e90e1f04f122c0bf4eb722c5615f638531e04809f339a154a25ca64700ecabc48569feb5760b5b22882ab2797a3457a201aba4bbe3f749caa52c5e8e_1280.jpg", "description": "Oats and honey granola bars"},
    {"id": 20, "name": "Pretzels", "price": 3.29, "category": "Snacks", "stock": 50, "image": "https://pixabay.com/get/g617f32ce4a1373d5f75929fd87d85b0776a6e9720c0ab063b3d7de4b52e1db370d212f7ec2463632b4de80a8bc64498f8b49990cae5f9578fec0475ea5fa9c3f_1280.jpg", "description": "Salted twisted pretzels"},
    {"id": 21, "name": "Popcorn", "price": 2.99, "category": "Snacks", "stock": 65, "image": "https://pixabay.com/get/g07b71306acbf81aad77baf7bd16cd03ca14e053f297766a2b328ace8065a9440ffa5bfd4f81004cd7446ab529cc5d7ad80ffcadf77b8d636db83fb1dcc6bad56_1280.jpg", "description": "Butter flavored popcorn"},
    
    # Beverages
    {"id": 22, "name": "Orange Juice", "price": 4.99, "category": "Beverages", "stock": 35, "image": "https://pixabay.com/get/g427cd7a884a1be39e53b69cebf5ad60ce495524d53491d25ece41691af5d042f6c5c1b71f85e40acd8ffa5e4100929f7de26aa4331fc140a3d23d399093eacb4_1280.jpg", "description": "Fresh squeezed orange juice"},
    {"id": 23, "name": "Coffee Beans", "price": 12.99, "category": "Beverages", "stock": 25, "image": "https://pixabay.com/get/g243d3983d9ccbab723b831cb7b1621fba55d6444e288a5bb3efa458cc25647b2d6be0785278dd637788406a6e04e12a8182c651e45c79e36e3a86b36652d9787_1280.jpg", "description": "Premium arabica coffee beans"},
    {"id": 24, "name": "Green Tea", "price": 6.49, "category": "Beverages", "stock": 40, "image": "https://pixabay.com/get/gc13a1fef319abb563d703a86a40630bdebe2964d1408df37b84e24775a35f258ee9ec05e070a59bad45532afeeb030a79b28e1335873206f4969e5672bff4fb5_1280.jpg", "description": "Organic green tea bags"},
    {"id": 25, "name": "Sparkling Water", "price": 3.99, "category": "Beverages", "stock": 60, "image": "https://pixabay.com/get/g28a1d9e2e9c8734acc8c6fd09e03363fe65dcee2fdc3086f333d8b2457f3d01b36e6d44f52175417dcc58c9cfcce70c3e71a80ee8844679fae199029c6da95d7_1280.jpg", "description": "Naturally flavored sparkling water"},
    {"id": 26, "name": "Energy Drink", "price": 2.79, "category": "Beverages", "stock": 45, "image": "https://pixabay.com/get/gaacd38b39f261a554813119ecc413a70430c035500fa4efd9ac8a81ad657c54a78d50e14e20853980d2d39719a85a4d301f7fd8a381aa14527e8abeba7373cc5_1280.jpg", "description": "Sugar-free energy drink"},
    {"id": 27, "name": "Smoothie Mix", "price": 7.99, "category": "Beverages", "stock": 20, "image": "https://pixabay.com/get/gdb454aa4e26d1da2c08a2b70697cb9cf0dc9b7b20ce9809dffb0925bd91def880e593f3bd04a023a02b432074c9977faa2c5f8fb2b0c078759c779741909d97f_1280.jpg", "description": "Tropical fruit smoothie mix"},
    
    # Dairy
    {"id": 28, "name": "Milk", "price": 3.49, "category": "Dairy", "stock": 50, "image": "https://pixabay.com/get/g82976eefe07100c227ff9d27f6f90c91e331147879c88bbd7a33b8cb55bd860d4773505cd37714e9c63927b401e07e536d633e96c25860870bcbfa0962b868dd_1280.jpg", "description": "Fresh whole milk"},
    {"id": 29, "name": "Greek Yogurt", "price": 5.99, "category": "Dairy", "stock": 35, "image": "https://pixabay.com/get/g17251905e90e1f04f122c0bf4eb722c5615f638531e04809f339a154a25ca64700ecabc48569feb5760b5b22882ab2797a3457a201aba4bbe3f749caa52c5e8e_1280.jpg", "description": "Creamy Greek yogurt"},
    {"id": 30, "name": "Cheese", "price": 6.49, "category": "Dairy", "stock": 40, "image": "https://pixabay.com/get/g617f32ce4a1373d5f75929fd87d85b0776a6e9720c0ab063b3d7de4b52e1db370d212f7ec2463632b4de80a8bc64498f8b49990cae5f9578fec0475ea5fa9c3f_1280.jpg", "description": "Sharp cheddar cheese"},
    {"id": 31, "name": "Butter", "price": 4.99, "category": "Dairy", "stock": 45, "image": "https://pixabay.com/get/g07b71306acbf81aad77baf7bd16cd03ca14e053f297766a2b328ace8065a9440ffa5bfd4f81004cd7446ab529cc5d7ad80ffcadf77b8d636db83fb1dcc6bad56_1280.jpg", "description": "Unsalted butter"},
    {"id": 32, "name": "Cream Cheese", "price": 3.99, "category": "Dairy", "stock": 30, "image": "https://pixabay.com/get/g427cd7a884a1be39e53b69cebf5ad60ce495524d53491d25ece41691af5d042f6c5c1b71f85e40acd8ffa5e4100929f7de26aa4331fc140a3d23d399093eacb4_1280.jpg", "description": "Philadelphia cream cheese"},
    
    # Meat & Seafood
    {"id": 33, "name": "Chicken Breast", "price": 9.99, "category": "Meat", "stock": 25, "image": "https://pixabay.com/get/g243d3983d9ccbab723b831cb7b1621fba55d6444e288a5bb3efa458cc25647b2d6be0785278dd637788406a6e04e12a8182c651e45c79e36e3a86b36652d9787_1280.jpg", "description": "Boneless chicken breast"},
    {"id": 34, "name": "Ground Beef", "price": 8.49, "category": "Meat", "stock": 20, "image": "https://pixabay.com/get/gc13a1fef319abb563d703a86a40630bdebe2964d1408df37b84e24775a35f258ee9ec05e070a59bad45532afeeb030a79b28e1335873206f4969e5672bff4fb5_1280.jpg", "description": "Lean ground beef"},
    {"id": 35, "name": "Salmon Fillet", "price": 14.99, "category": "Seafood", "stock": 15, "image": "https://pixabay.com/get/g28a1d9e2e9c8734acc8c6fd09e03363fe65dcee2fdc3086f333d8b2457f3d01b36e6d44f52175417dcc58c9cfcce70c3e71a80ee8844679fae199029c6da95d7_1280.jpg", "description": "Fresh Atlantic salmon"},
    {"id": 36, "name": "Shrimp", "price": 12.99, "category": "Seafood", "stock": 18, "image": "https://pixabay.com/get/gaacd38b39f261a554813119ecc413a70430c035500fa4efd9ac8a81ad657c54a78d50e14e20853980d2d39719a85a4d301f7fd8a381aa14527e8abeba7373cc5_1280.jpg", "description": "Large tiger shrimp"},
    
    # Bakery
    {"id": 37, "name": "Sourdough Bread", "price": 4.49, "category": "Bakery", "stock": 30, "image": "https://pixabay.com/get/gdb454aa4e26d1da2c08a2b70697cb9cf0dc9b7b20ce9809dffb0925bd91def880e593f3bd04a023a02b432074c9977faa2c5f8fb2b0c078759c779741909d97f_1280.jpg", "description": "Artisan sourdough bread"},
    {"id": 38, "name": "Croissants", "price": 6.99, "category": "Bakery", "stock": 25, "image": "https://pixabay.com/get/g82976eefe07100c227ff9d27f6f90c91e331147879c88bbd7a33b8cb55bd860d4773505cd37714e9c63927b401e07e536d633e96c25860870bcbfa0962b868dd_1280.jpg", "description": "Buttery French croissants"},
    {"id": 39, "name": "Bagels", "price": 5.49, "category": "Bakery", "stock": 40, "image": "https://pixabay.com/get/g17251905e90e1f04f122c0bf4eb722c5615f638531e04809f339a154a25ca64700ecabc48569feb5760b5b22882ab2797a3457a201aba4bbe3f749caa52c5e8e_1280.jpg", "description": "Everything bagels"},
    {"id": 40, "name": "Donuts", "price": 7.99, "category": "Bakery", "stock": 20, "image": "https://pixabay.com/get/g617f32ce4a1373d5f75929fd87d85b0776a6e9720c0ab063b3d7de4b52e1db370d212f7ec2463632b4de80a8bc64498f8b49990cae5f9578fec0475ea5fa9c3f_1280.jpg", "description": "Glazed donuts variety pack"},
    
    # Frozen Foods
    {"id": 41, "name": "Frozen Pizza", "price": 8.99, "category": "Frozen", "stock": 35, "image": "https://pixabay.com/get/g07b71306acbf81aad77baf7bd16cd03ca14e053f297766a2b328ace8065a9440ffa5bfd4f81004cd7446ab529cc5d7ad80ffcadf77b8d636db83fb1dcc6bad56_1280.jpg", "description": "Margherita frozen pizza"},
    {"id": 42, "name": "Ice Cream", "price": 6.99, "category": "Frozen", "stock": 40, "image": "https://pixabay.com/get/g427cd7a884a1be39e53b69cebf5ad60ce495524d53491d25ece41691af5d042f6c5c1b71f85e40acd8ffa5e4100929f7de26aa4331fc140a3d23d399093eacb4_1280.jpg", "description": "Vanilla bean ice cream"},
    {"id": 43, "name": "Frozen Berries", "price": 5.99, "category": "Frozen", "stock": 30, "image": "https://pixabay.com/get/g243d3983d9ccbab723b831cb7b1621fba55d6444e288a5bb3efa458cc25647b2d6be0785278dd637788406a6e04e12a8182c651e45c79e36e3a86b36652d9787_1280.jpg", "description": "Mixed frozen berries"},
    {"id": 44, "name": "Frozen Vegetables", "price": 4.49, "category": "Frozen", "stock": 45, "image": "https://pixabay.com/get/gc13a1fef319abb563d703a86a40630bdebe2964d1408df37b84e24775a35f258ee9ec05e070a59bad45532afeeb030a79b28e1335873206f4969e5672bff4fb5_1280.jpg", "description": "Mixed frozen vegetables"},
    
    # Pantry
    {"id": 45, "name": "Pasta", "price": 2.99, "category": "Pantry", "stock": 60, "image": "https://pixabay.com/get/g28a1d9e2e9c8734acc8c6fd09e03363fe65dcee2fdc3086f333d8b2457f3d01b36e6d44f52175417dcc58c9cfcce70c3e71a80ee8844679fae199029c6da95d7_1280.jpg", "description": "Spaghetti pasta"},
    {"id": 46, "name": "Rice", "price": 4.99, "category": "Pantry", "stock": 50, "image": "https://pixabay.com/get/gaacd38b39f261a554813119ecc413a70430c035500fa4efd9ac8a81ad657c54a78d50e14e20853980d2d39719a85a4d301f7fd8a381aa14527e8abeba7373cc5_1280.jpg", "description": "Jasmine white rice"},
    {"id": 47, "name": "Olive Oil", "price": 8.99, "category": "Pantry", "stock": 25, "image": "https://pixabay.com/get/gdb454aa4e26d1da2c08a2b70697cb9cf0dc9b7b20ce9809dffb0925bd91def880e593f3bd04a023a02b432074c9977faa2c5f8fb2b0c078759c779741909d97f_1280.jpg", "description": "Extra virgin olive oil"},
    {"id": 48, "name": "Honey", "price": 6.49, "category": "Pantry", "stock": 30, "image": "https://pixabay.com/get/g82976eefe07100c227ff9d27f6f90c91e331147879c88bbd7a33b8cb55bd860d4773505cd37714e9c63927b401e07e536d633e96c25860870bcbfa0962b868dd_1280.jpg", "description": "Pure wildflower honey"},
    {"id": 49, "name": "Canned Tomatoes", "price": 2.49, "category": "Pantry", "stock": 55, "image": "https://pixabay.com/get/g17251905e90e1f04f122c0bf4eb722c5615f638531e04809f339a154a25ca64700ecabc48569feb5760b5b22882ab2797a3457a201aba4bbe3f749caa52c5e8e_1280.jpg", "description": "Crushed canned tomatoes"},
    {"id": 50, "name": "Spices Mix", "price": 7.99, "category": "Pantry", "stock": 40, "image": "https://pixabay.com/get/g617f32ce4a1373d5f75929fd87d85b0776a6e9720c0ab063b3d7de4b52e1db370d212f7ec2463632b4de80a8bc64498f8b49990cae5f9578fec0475ea5fa9c3f_1280.jpg", "description": "Essential cooking spices"}
]

# Store orders, delivery boys, and restaurant items
ORDERS = []
DELIVERY_BOYS = []
RESTAURANT_ITEMS = []

@app.route('/')
def homepage():
    """Homepage with featured products and categories"""
    featured_products = PRODUCTS[:8]  # First 8 products as featured
    categories = list(set([product['category'] for product in PRODUCTS]))
    return render_template('index.html', 
                         page='home', 
                         products=featured_products,
                         categories=categories)

@app.route('/products')
def products():
    """Product listing page with filtering"""
    category = request.args.get('category', '')
    min_price = request.args.get('min_price', 0, type=float)
    max_price = request.args.get('max_price', 100, type=float)
    
    filtered_products = PRODUCTS
    
    if category:
        filtered_products = [p for p in filtered_products if p['category'].lower() == category.lower()]
    
    filtered_products = [p for p in filtered_products if min_price <= p['price'] <= max_price]
    
    categories = list(set([product['category'] for product in PRODUCTS]))
    
    return render_template('index.html', 
                         page='products', 
                         products=filtered_products,
                         categories=categories,
                         selected_category=category)

@app.route('/search')
def search():
    """Live search functionality"""
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify([])
    
    results = []
    for product in PRODUCTS:
        if query in product['name'].lower() or query in product['category'].lower():
            results.append(product)
    
    return jsonify(results[:10])  # Limit to 10 results

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/checkout')
def checkout_page():
    """Checkout page"""
    return render_template('index.html', page='checkout')

@app.route('/checkout', methods=['POST'])
def process_checkout():
    """Process checkout form"""
    try:
        data = request.get_json()
        
        # Generate order ID
        order_id = f"ORD{len(ORDERS) + 1:06d}"
        
        # Create order
        order = {
            'id': order_id,
            'customer_name': data.get('name'),
            'phone': data.get('phone'),
            'address': data.get('address'),
            'pincode': data.get('pincode'),
            'delivery_time': data.get('delivery_time'),
            'items': data.get('items', []),
            'total': data.get('total', 0),
            'created_at': datetime.now().isoformat(),
            'status': 'confirmed'
        }
        
        ORDERS.append(order)
        
        return jsonify({
            'success': True, 
            'order_id': order_id,
            'estimated_delivery': '15-30 minutes'
        })
    
    except Exception as e:
        logging.error(f"Checkout error: {e}")
        return jsonify({'success': False, 'error': 'Failed to process order'}), 400

@app.route('/order-summary')
def order_summary():
    """Order summary page"""
    order_id = request.args.get('order_id')
    order = None
    
    if order_id:
        order = next((o for o in ORDERS if o['id'] == order_id), None)
    
    return render_template('index.html', page='order_summary', order=order)

@app.route('/register-delivery', methods=['GET', 'POST'])
def register_delivery():
    """Delivery boy registration"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            
            delivery_boy = {
                'id': len(DELIVERY_BOYS) + 1,
                'name': data.get('name'),
                'phone': data.get('phone'),
                'delivery_area': data.get('delivery_area'),
                'registered_at': datetime.now().isoformat(),
                'status': 'active'
            }
            
            DELIVERY_BOYS.append(delivery_boy)
            
            return jsonify({
                'success': True, 
                'message': 'Registration successful! We will contact you soon.'
            })
        
        except Exception as e:
            logging.error(f"Delivery registration error: {e}")
            return jsonify({'success': False, 'error': 'Registration failed'}), 400
    
    return render_template('index.html', page='register_delivery')

@app.route('/restaurant-manager')
def restaurant_manager():
    """Restaurant manager portal"""
    return render_template('index.html', page='restaurant_manager', restaurant_items=RESTAURANT_ITEMS)

@app.route('/add-restaurant-item', methods=['POST'])
def add_restaurant_item():
    """Add/edit restaurant items"""
    try:
        data = request.get_json()
        
        item = {
            'id': len(RESTAURANT_ITEMS) + 1,
            'name': data.get('name'),
            'price': float(data.get('price', 0)),
            'category': data.get('category'),
            'description': data.get('description'),
            'stock': int(data.get('stock', 0)),
            'image': data.get('image', ''),
            'created_at': datetime.now().isoformat()
        }
        
        RESTAURANT_ITEMS.append(item)
        
        return jsonify({
            'success': True, 
            'message': 'Item added successfully!',
            'item': item
        })
    
    except Exception as e:
        logging.error(f"Add item error: {e}")
        return jsonify({'success': False, 'error': 'Failed to add item'}), 400

@app.route('/delete-restaurant-item/<int:item_id>', methods=['DELETE'])
def delete_restaurant_item(item_id):
    """Delete restaurant item"""
    try:
        global RESTAURANT_ITEMS
        RESTAURANT_ITEMS = [item for item in RESTAURANT_ITEMS if item['id'] != item_id]
        
        return jsonify({'success': True, 'message': 'Item deleted successfully!'})
    
    except Exception as e:
        logging.error(f"Delete item error: {e}")
        return jsonify({'success': False, 'error': 'Failed to delete item'}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
