from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.utils import secure_filename
import os
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'aymen-shop-secret-key-2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Admin Credentials
ADMIN_USER = 'admin'
ADMIN_PASS = 'aymen123@'

# Upload Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Mail Configuration (GMAIL)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'ghoriebmohamed9@gmail.com'
app.config['MAIL_PASSWORD'] = 'rcgqhfgqeudhagrq'
app.config['MAIL_DEFAULT_SENDER'] = ('ACROW DZ', 'ghoriebmohamed9@gmail.com')

mail = Mail(app)
db = SQLAlchemy(app)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

from datetime import datetime
from sqlalchemy import func

# --- Models ---
# --- Models ---
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    wilaya = db.Column(db.String(50), nullable=False)
    address = db.Column(db.Text, nullable=False)
    total = db.Column(db.Float, nullable=False)
    items = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Pending')

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(50), nullable=False)
    details = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.Column(db.String(50), default='Admin')

class ClientRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='New')

# --- Helpers ---
def log_audit(action, details):
    try:
        log = AuditLog(action=action, details=details)
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        print(f"Failed to log audit: {e}")

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if username == ADMIN_USER and password == ADMIN_PASS:
            session['admin_logged_in'] = True
            log_audit('Login', 'Admin logged in successfully.')
            flash('Logged in successfully.', 'success')
            return redirect(url_for('admin'))
        else:
            log_audit('Login Attempt', f'Failed login attempt for user: {username}')
            flash('Invalid credentials.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    log_audit('Logout', 'Admin logged out.')
    session.pop('admin_logged_in', None)
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/')
def index():
    products = db.session.execute(db.select(Product)).scalars().all()
    return render_template('index.html', products=products)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form['subject']
        message = request.form['message']
        
        new_request = ClientRequest(name=name, email=email, subject=subject, message=message)
        db.session.add(new_request)
        db.session.commit()
        
        flash('Your message has been sent successfully!', 'success')
        return redirect(url_for('contact'))
        
    return render_template('contact.html')

@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('q', '')
    if query:
        # Search in name or category
        products = db.session.execute(
            db.select(Product).filter(
                (Product.name.contains(query)) | 
                (Product.category.contains(query)) |
                (Product.description.contains(query))
            )
        ).scalars().all()
    else:
        products = []
    
    return render_template('index.html', products=products, search_query=query)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = []
    
    cart = session['cart']
    found = False
    for item in cart:
        if item['id'] == product_id:
            item['qty'] += 1
            found = True
            break
    if not found:
        cart.append({'id': product_id, 'qty': 1})
    
    session.modified = True
    flash('Item added to cart!', 'success')
    return redirect(url_for('index'))

@app.route('/cart')
def cart():
    cart_items = []
    total_price = 0
    if 'cart' in session:
        for item in session['cart']:
            product = db.session.get(Product, item['id'])
            if product:
                cart_items.append({
                    'product': product,
                    'qty': item['qty'],
                    'subtotal': product.price * item['qty']
                })
                total_price += product.price * item['qty']
    
    return render_template('cart.html', cart_items=cart_items, total=total_price)

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        session['cart'] = [item for item in cart if item['id'] != product_id]
        session.modified = True
    return redirect(url_for('cart'))

@app.route('/update_cart/<int:product_id>/<action>')
def update_cart(product_id, action):
    if 'cart' in session:
        cart = session['cart']
        for item in cart:
            if item['id'] == product_id:
                if action == 'increase':
                    item['qty'] += 1
                elif action == 'decrease':
                    if item['qty'] > 1:
                        item['qty'] -= 1
                    else:
                        # Remove item if quantity becomes 0
                        cart = [i for i in cart if i['id'] != product_id]
                        session['cart'] = cart
                        session.modified = True
                        flash('Item removed from cart', 'success')
                        return redirect(url_for('cart'))
                break
        session.modified = True
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if not session.get('cart'):
        return redirect(url_for('index'))

    cart_items = []
    total_price = 0
    for item in session['cart']:
        product = db.session.get(Product, item['id'])
        if product:
            cart_items.append({
                'product': product,
                'qty': item['qty'],
                'subtotal': product.price * item['qty']
            })
            total_price += product.price * item['qty']

    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        phone = request.form['phone']
        wilaya = request.form['wilaya']
        address = request.form['address']
        
        # Save Order to DB
        items_str = ", ".join([f"{item['product'].name} (x{item['qty']})" for item in cart_items])
        new_order = Order(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            wilaya=wilaya,
            address=address,
            total=total_price,
            items=items_str
        )
        db.session.add(new_order)
        db.session.commit()

        # Construct Email Body
        msg_body = f"New Order from {first_name} {last_name} ({email})\n"
        msg_body += f"Phone: {phone}\n"
        msg_body += f"Wilaya: {wilaya}\n"
        msg_body += f"Address: {address}\n\n"
        msg_body += "Items:\n"
        for item in cart_items:
            msg_body += f"- {item['product'].name} x{item['qty']} : {item['subtotal']} DZD\n"
        msg_body += f"\nTotal: {total_price} DZD"
        
        try:
            msg = Message("New Order - Aymen Shop",
                          recipients=[app.config['MAIL_USERNAME'], email]) # Send to admin and user
            msg.body = msg_body
            mail.send(msg)
            
            session.pop('cart', None) # Clear cart
            flash('Order placed successfully! Check your email.', 'success')
            return redirect(url_for('order_success', order_id=new_order.id))
        except Exception as e:
            flash(f'Error sending email: {str(e)}', 'danger')
            return redirect(url_for('checkout'))

    return render_template('checkout.html', cart_items=cart_items, total=total_price)

@app.route('/order-success')
def order_success():
    order_id = request.args.get('order_id')
    order = None
    if order_id:
        order = db.session.get(Order, int(order_id))
    return render_template('success.html', order=order)

@app.route('/aymen-secure-admin-dashboard/delete-order/<int:order_id>')
@login_required
def delete_order(order_id):
    order = db.session.get(Order, order_id)
    if order:
        log_audit('Delete Order', f'Deleted order ID: {order_id} for {order.first_name} {order.last_name}')
        db.session.delete(order)
        db.session.commit()
        flash('Order deleted successfully!', 'success')
    return redirect(url_for('admin'))

@app.route('/aymen-secure-admin-dashboard/update-order-status/<int:order_id>')
@login_required
def update_order_status(order_id):
    order = db.session.get(Order, order_id)
    if order:
        old_status = order.status
        order.status = 'Completed' if order.status == 'Pending' else 'Pending'
        db.session.commit()
        log_audit('Update Status', f'Updated order ID: {order_id} status from {old_status} to {order.status}')
        flash(f'Order status updated to {order.status}!', 'success')
    return redirect(url_for('admin'))

@app.route('/aymen-secure-admin-dashboard/delete/<int:product_id>')
@login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    product_name = product.name
    db.session.delete(product)
    db.session.commit()
    log_audit('Delete Product', f'Deleted product: {product_name}')
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin'))

@app.route('/aymen-secure-admin-dashboard', methods=['GET', 'POST'])
@login_required
def admin():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        category = request.form['category']
        description = request.form.get('description', '')
        
        # Ensure upload folder exists
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
        
        # Handle Image Upload
        if 'image' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['image']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            print(f"Image saved to: {filepath}")  # Debug message
            
            new_product = Product(name=name, price=price, image=filename, category=category, description=description)
            db.session.add(new_product)
            db.session.commit()
            log_audit('Add Product', f'Added new product: {name}')
            flash('Product added successfully!', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Invalid file type. Allowed: png, jpg, jpeg, gif', 'danger')
            
    products = Product.query.all()
    
    # Statistics
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(func.sum(Order.total)).scalar() or 0
    recent_orders = Order.query.order_by(Order.date.desc()).limit(5).all()
    
    # Logs and Requests
    audit_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(50).all()
    client_requests = ClientRequest.query.order_by(ClientRequest.date.desc()).limit(20).all()
    
    return render_template('admin.html', products=products, 
                           total_products=total_products, 
                           total_orders=total_orders, 
                           total_revenue=total_revenue,
                           recent_orders=recent_orders,
                           audit_logs=audit_logs,
                           client_requests=client_requests)

@app.context_processor
def inject_cart_count():
    count = 0
    if 'cart' in session:
        for item in session['cart']:
            count += item['qty']
    return dict(cart_count=count)

# --- Init DB ---
# Ensure DB is created on startup (also for Render)
with app.app_context():
    # Ensure upload folder exists
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        try:
            os.makedirs(app.config['UPLOAD_FOLDER'])
        except OSError:
            pass # Ignore if it exists or permission issue on read-only system
            
    db.create_all()
    # Check if we need to seed
    # Check if we need to seed
    try:
        flag_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'seeded.txt')
        
        # Ensure instance folder exists
        if not os.path.exists(os.path.dirname(flag_file)):
             try:
                 os.makedirs(os.path.dirname(flag_file))
             except OSError:
                 pass

        if not os.path.exists(flag_file):
            if Product.query.count() == 0:
                # Seed data (Supplements) - Using online images
                p1 = Product(name="Gold Standard Whey", price=12500, image="https://images.unsplash.com/photo-1593095948071-474c5cc2989d?w=400", category="Protein", description="Premium whey protein isolate for muscle recovery.")
                p2 = Product(name="BCAA Energy Blast", price=4500, image="https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400", category="Amino Acids", description="Intra-workout BCAA powder with electrolytes.")
                p3 = Product(name="Mega Multi-V", price=3200, image="https://images.unsplash.com/photo-1556656793-08538906a9f8?w=400", category="Wellness", description="Complete daily multivitamin for peak performance.")
                
                db.session.add_all([p1, p2, p3])
                db.session.commit()
                print("Database seeded!")
            
            # Create flag file
            with open(flag_file, 'w') as f:
                f.write('seeded')
    except Exception as e:
        print(f"Error seeding DB: {e}")

if __name__ == '__main__':
    app.run(debug=True)
