from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import re  # pour valider l'email

app = Flask(__name__)
app.secret_key = 'secret_key'

# Configuration base de données SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///annazone.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Regex de validation email
EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

NAME_REGEX = re.compile(
    r"^[A-Za-zÀ-ÖØ-öø-ÿ\s'-]+$"
)

def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email or ""))

def is_valid_name(name: str) -> bool:
    return bool(NAME_REGEX.match(name or ""))



# Modèles BDD
class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

    products = db.relationship("Product", backref="category", lazy=True)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200), nullable=False, default="image.jpg")
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    birthdate = db.Column(db.Date, nullable=False)

    username = db.Column(db.String(100), nullable=False, unique=True)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)

    orders = db.relationship("Order", backref="user", lazy=True)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default="pending")

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    items = db.relationship("OrderItem", backref="order", lazy=True)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)

    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)

    product = db.relationship("Product", lazy=True)


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


def login_required(f):
    @wraps(f) 
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Vous devez être connecté pour accéder à cette page.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function
#@wraps(f) est un petit utilitaire du module functools qui sert à décorer un wrapper 
# (la fonction interne que crée ton décorateur) pour lui copier certaines métadonnées 
# de la fonction d’origine f.

def get_cart():
    """Panier stocké dans la session sous forme de dict {product_id(str): quantity(int)}"""
    return session.get("cart", {})


def save_cart(cart):
    session["cart"] = cart
    session.modified = True


# Routes

# Route Home : catalogue
@app.route('/')
def home():
    products = Product.query.all()
    categories = Category.query.all()
    user = get_current_user()
    return render_template('home.html',
                           products=products,
                           categories=categories,
                           user=user)


@app.route('/about')
def about():
    user = get_current_user()
    return render_template('about.html', user=user)


@app.route('/contact')
def contact():
    user = get_current_user()
    return render_template('contact.html', user=user)


# Authentification
@app.route('/register', methods=['GET', 'POST'])
def register():
    user = get_current_user()
    if request.method == 'POST':
        first_name = request.form['first_name'].strip()
        last_name = request.form['last_name'].strip()
        birthdate_str = request.form['birthdate'].strip()
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        # Champs obligatoires
        if not (first_name and last_name and birthdate_str and username and email and password):
            flash("Tous les champs sont obligatoires.", "error")
            return redirect(url_for('register'))

        # Nom / prénom = seulement lettres, espaces, tirets, apostrophes
        if not is_valid_name(first_name) or not is_valid_name(last_name):
            flash("Le nom et le prénom doivent contenir uniquement des lettres.", "error")
            return redirect(url_for('register'))

        # Date de naissance
        try:
            birthdate = datetime.strptime(birthdate_str, "%Y-%m-%d").date()
        except ValueError:
            flash("La date de naissance n'est pas valide.", "error")
            return redirect(url_for('register'))

        # Date dans le passé
        today = date.today()
        if birthdate >= today:
            flash("La date de naissance doit être dans le passé.", "error")
            return redirect(url_for('register'))

        # On évite les dates trop anciennes
        if birthdate.year < 1900:
            flash("La date de naissance est trop ancienne.", "error")
            return redirect(url_for('register'))

        # Email valide
        if not is_valid_email(email):
            flash("L'adresse e-mail n'est pas valide.", "error")
            return redirect(url_for('register'))

        # Mot de passe longueur minimale
        if len(password) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.", "error")
            return redirect(url_for('register'))

        # Unicité username / email
        existing_username = User.query.filter_by(username=username).first()
        if existing_username:
            flash("Ce nom d'utilisateur est déjà utilisé.", "error")
            return redirect(url_for('register'))

        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            flash("Cet e-mail est déjà utilisé.", "error")
            return redirect(url_for('register'))

        # Création utilisateur
        user_obj = User(
            first_name=first_name,
            last_name=last_name,
            birthdate=birthdate,
            username=username,
            email=email
        )
        user_obj.set_password(password)
        db.session.add(user_obj)
        db.session.commit()

        # connexion automatique après inscription
        session['user_id'] = user_obj.id
        flash("Inscription réussie, vous êtes connecté.", "success")
        return redirect(url_for('home'))

    return render_template('register.html', user=user)



@app.route('/login', methods=['GET', 'POST'])
def login():
    user = get_current_user()
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        user_obj = User.query.filter_by(username=username).first()
        # si l'utilisateur n'existe pas ou mot de passe faux donc pas de connexion
        if user_obj and user_obj.check_password(password):
            session['user_id'] = user_obj.id
            flash("Connexion réussie.", "success")
            next_url = request.args.get('next')
            return redirect(next_url or url_for('home'))
        else:
            flash("Identifiants invalides ou utilisateur inexistant.", "error")
            return redirect(url_for('login'))

    return render_template('login.html', user=user)


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for('home'))



# Panier
@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    Product.query.get_or_404(product_id)  # vérifie l'existence
    cart = get_cart()
    pid = str(product_id)
    cart[pid] = cart.get(pid, 0) + 1
    save_cart(cart)
    flash("Produit ajouté au panier.", "success")
    return redirect(url_for('home'))


@app.route('/cart')
def cart():
    user = get_current_user()
    cart = get_cart()
    items = []
    total = 0.0

    for pid_str, qty in cart.items():
        product = Product.query.get(int(pid_str))
        if not product:
            continue
        line_total = product.price * qty
        total += line_total
        items.append({
            "product": product,
            "quantity": qty,
            "line_total": line_total
        })

    return render_template('cart.html',
                           items=items,
                           total=total,
                           user=user)


@app.route('/remove_from_cart/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    cart = get_cart()
    pid = str(product_id)
    if pid in cart:
        cart.pop(pid)
    save_cart(cart)
    flash("Produit retiré du panier.", "info")
    return redirect(url_for('cart'))


@app.route('/update_cart/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    """Incrémente ou décrémente la quantité d'un produit dans le panier."""
    action = request.form.get("action")
    cart = get_cart()
    pid = str(product_id)

    if pid not in cart:
        return redirect(url_for('cart'))

    if action == "inc":
        cart[pid] = cart.get(pid, 0) + 1
    elif action == "dec":
        cart[pid] = cart.get(pid, 0) - 1
        if cart[pid] <= 0:
            cart.pop(pid)

    save_cart(cart)
    return redirect(url_for('cart'))


# Commande
@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    user = get_current_user()
    cart = get_cart()

    if not cart:
        flash("Votre panier est vide.", "error")
        return redirect(url_for('cart'))

    # Création de la commande
    order = Order(user_id=user.id, status="pending")
    db.session.add(order)
    db.session.commit()

    # Création des lignes de la commande
    for pid_str, qty in cart.items():
        product = Product.query.get(int(pid_str))
        if not product:
            continue
        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=qty,
            unit_price=product.price
        )
        db.session.add(item)

    db.session.commit()

    # vider le panier
    save_cart({})
    flash(f"Commande {order.id} créée avec succès.", "success")
    return redirect(url_for('list_orders'))


@app.route('/orders')
@login_required
def list_orders():
    user = get_current_user()
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=orders, user=user)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)