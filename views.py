from flask import Blueprint, redirect, render_template, request, session, url_for, flash
from flask_login import login_required, login_user,logout_user, current_user
from models import User
from odoo_client import *

bp = Blueprint('connect', __name__)

@bp.route('/', methods=['GET', 'POST'])
def index():
    # 1) Si l'utilisateur est déjà connecté → on l'envoie directement à l'accueil
    if current_user.is_authenticated:
        return redirect(url_for('connect.accueil'))

    # 2) Affichage simple du formulaire en GET
    if request.method == 'GET':
        return render_template('index.html')

    # 3) Traitement du formulaire en POST
    username = request.form.get('username')
    password = request.form.get('password')
    database = request.form.get('database')

    uid, session_id = authenticate_with_odoo(database, username, password)
    # print(f"UID obtenu : {uid}, session_id : {session_id}")

    if not uid or not session_id:
        # Identifiants invalides → on reste sur la page de login avec un message
        return render_template('index.html', error="Login / mot de passe / base invalides")

    # Création de l'objet User pour Flask-Login
    user = User(uid=uid, username=username, database=database)

    # Sauvegarde des infos Odoo dans la session Flask
    session['odoo_db'] = database
    session['odoo_uid'] = uid
    session['odoo_session_id'] = session_id

    # Connexion côté Flask
    login_user(user)

    # Redirection vers la page d'accueil après connexion
    return redirect(url_for('connect.accueil'))


@bp.route('/accueil')
@login_required
def accueil():
    return render_template('accueil.html')


@bp.route('/produits')
@login_required
def liste_produits():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    q = request.args.get('q', '', type=str)   # terme de recherche

    db = session.get('odoo_db')
    uid = session.get('odoo_uid')
    session_id = session.get('odoo_session_id')

    products, total = search_products_paginated(
        db=db,
        uid=uid,
        session_id=session_id,
        limit=per_page,
        offset=(page - 1) * per_page,
        search=q,
    )

    total_pages = (total + per_page - 1) // per_page
    has_prev = page > 1
    has_next = page < total_pages

    return render_template(
        'produits.html',
        products=products,
        page=page,
        total_pages=total_pages,
        has_prev=has_prev,
        has_next=has_next
    )

@bp.route('/produits/nouveau', methods=['GET', 'POST'])
@login_required
def nouveau_produit():
    if request.method == 'GET':
        # Affiche le formulaire
        return render_template('produit_nouveau.html')

    # POST : récupération des champs du formulaire
    name = request.form.get('name')
    list_price_raw = request.form.get('list_price')

    if not name or not list_price_raw:
        error = "Nom et prix sont obligatoires."
        return render_template('produit_nouveau.html', error=error)

    try:
        list_price = float(list_price_raw)
    except ValueError:
        error = "Le prix doit être un nombre."
        return render_template('produit_nouveau.html', error=error)

    db = session.get('odoo_db')
    uid = session.get('odoo_uid')
    session_id = session.get('odoo_session_id')

    try:
        product_id = create_product(
            db=db,
            uid=uid,
            session_id=session_id,
            name=name,
            list_price=list_price
        )
        print("Produit créé avec ID :", product_id)
        flash(f"Produit '{name}' créé avec succès (ID {product_id}).", "success")
        return redirect(url_for('connect.liste_produits'))

    except Exception as e:
        print("Erreur lors de la création du produit :", e)
        error = "Erreur lors de la création du produit."
        return render_template('produit_nouveau.html', error=error)
    

@bp.route('/commande/nouvelle', methods=['GET', 'POST'])
@login_required
def creer_commande():
    db = session.get('odoo_db')
    uid = session.get('odoo_uid')
    session_id = session.get('odoo_session_id')

    if request.method == 'GET':
        # Charger les produits pour le select
        products = get_products_for_order(db=db, uid=uid, session_id=session_id)
        return render_template('commande_nouvelle.html', products=products)

    # POST : récupération des données du formulaire
    product_id = request.form.get('product_id')
    quantity_raw = request.form.get('quantity')

    if not product_id or not quantity_raw:
        error = "Veuillez sélectionner un produit et renseigner une quantité."
        products = get_products_for_order(db=db, uid=uid, session_id=session_id)
        return render_template('commande_nouvelle.html', products=products, error=error)

    try:
        quantity = float(quantity_raw)
        if quantity <= 0:
            raise ValueError
    except ValueError:
        error = "La quantité doit être un nombre positif."
        products = get_products_for_order(db=db, uid=uid, session_id=session_id)
        return render_template('commande_nouvelle.html', products=products, error=error)

    try:
        order_id = create_order(
            db=db,
            uid=uid,
            session_id=session_id,
            product_id=product_id,
            quantity=quantity
        )
        flash(f"Commande créée avec succès (ID {order_id}).", "success")
        return redirect(url_for('connect.accueil'))
    except Exception as e:
        print("Erreur lors de la création de la commande :", e)
        error = "Erreur lors de la création de la commande."
        products = get_products_for_order(db=db, uid=uid, session_id=session_id)
        return render_template('commande_nouvelle.html', products=products, error=error)
    
@bp.route('/commandes')
@login_required
def liste_commandes():
    page = request.args.get('page', 1, type=int)
    per_page = 10

    db = session.get('odoo_db')
    uid = session.get('odoo_uid')
    session_id = session.get('odoo_session_id')

    orders, total = search_orders_paginated(
        db=db,
        uid=uid,
        session_id=session_id,
        limit=per_page,
        offset=(page - 1) * per_page,
    )

    total_pages = (total + per_page - 1) // per_page
    has_prev = page > 1
    has_next = page < total_pages

    return render_template(
        'commandes.html',
        orders=orders,
        page=page,
        total_pages=total_pages,
        has_prev=has_prev,
        has_next=has_next
    )

@bp.route('/deconnexion')
@login_required
def deconnexion():
    logout_user()
    # Optionnel : vider aussi les infos Odoo de la session
    session.pop('odoo_db', None)
    session.pop('odoo_uid', None)
    session.pop('odoo_session_id', None)
    return redirect(url_for('connect.index'))
