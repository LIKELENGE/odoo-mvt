# odoo_client.py
import requests

ODOO_URL = "http://localhost:8069"  # adapte si besoin


def authenticate_with_odoo(db, username, password):
    """
    Retourne (uid, session_id) si l'authentification Odoo est OK, sinon (None, None).
    """
    url = f"{ODOO_URL}/web/session/authenticate"

    payload = {
        "jsonrpc": "2.0",
        "method": "call",
        "params": {
            "db": db,
            "login": username,
            "password": password
        }
    }

    try:
        resp = requests.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        print("Réponse Odoo (authenticate) :", data)

        if "error" in data:
            print("Erreur d'auth Odoo :", data["error"])
            return None, None

        result = data.get("result") or {}
        uid = result.get("uid")

        # session_id vient des cookies HTTP
        session_id = resp.cookies.get("session_id")
        print("DEBUG uid =", uid, "session_id =", session_id)

        if uid and session_id:
            return uid, session_id

    except Exception as e:
        print("Erreur lors de l'auth Odoo :", e)

    return None, None


def _call_kw(model, method, args=None, kwargs=None, session_id=None):
    """
    Appel générique à /web/dataset/call_kw.
    """
    url = f"{ODOO_URL}/web/dataset/call_kw"
    payload = {
        "jsonrpc": "2.0",
        "method": "call",
        "params": {
            "model": model,
            "method": method,
            "args": args or [],
            "kwargs": kwargs or {}
        }
    }

    headers = {}
    if session_id:
        headers["Cookie"] = f"session_id={session_id}"

    resp = requests.post(url, json=payload, headers=headers)
    resp.raise_for_status()
    data = resp.json()
    print(f"Réponse Odoo (_call_kw, {model}.{method}) :", data)

    if "error" in data:
        raise RuntimeError(f"Erreur Odoo sur {model}.{method} : {data['error']}")

    if "result" not in data:
        raise RuntimeError(f"Réponse Odoo inattendue (pas de 'result') : {data}")

    return data["result"]


# ─────────────────────────────────────────────────────────────
# PRODUITS
# ─────────────────────────────────────────────────────────────

def search_products_paginated(db, uid, session_id, limit, offset, search=""):
    """
    Retourne (records, total) pour les produits, avec recherche sur le nom et pagination.
    """
    if search:
        domain = [["name", "ilike", search]]
    else:
        domain = []

    total = _call_kw(
        model="product.product",
        method="search_count",
        args=[domain],
        kwargs={},
        session_id=session_id
    )

    records = _call_kw(
        model="product.product",
        method="search_read",
        args=[domain, ["name", "list_price"]],
        kwargs={"limit": limit, "offset": offset},
        session_id=session_id
    )

    return records, total


def create_product(db, uid, session_id, name, list_price):
    """
    Crée un produit dans Odoo (model product.product).
    Retourne l'ID du nouveau produit.
    """
    vals = {
        "name": name,
        "list_price": list_price,
    }

    product_id = _call_kw(
        model="product.product",
        method="create",
        args=[[vals]],   # liste contenant un dict
        kwargs={},
        session_id=session_id
    )

    return product_id


def get_products_for_order(db, uid, session_id, limit=100):
    """
    Récupère une liste de produits pour remplir le <select> du formulaire de commande.
    """
    domain = []  # tous les produits

    records = _call_kw(
        model="product.product",
        method="search_read",
        args=[domain, ["name", "list_price"]],
        kwargs={"limit": limit},
        session_id=session_id
    )

    return records


# ─────────────────────────────────────────────────────────────
# COMMANDES (utilisation du modèle standard sale.order)
# ─────────────────────────────────────────────────────────────

ORDER_MODEL = "sale.order"         # modèle standard des devis/commandes clients
ORDER_LINE_MODEL = "sale.order.line"  # modèle des lignes de commande (si besoin direct)


def create_order(db, uid, session_id, product_id, quantity):
    """
    Crée une commande client (sale.order) avec une seule ligne pour le produit donné.
    - Le client (partner_id) est récupéré depuis l'utilisateur connecté (res.users).
    """
    # 1) récupérer le partner_id de l'utilisateur connecté
    user_data = _call_kw(
        model="res.users",
        method="read",
        args=[[uid], ["partner_id"]],
        kwargs={},
        session_id=session_id
    )
    user = user_data[0]
    partner = user.get("partner_id")  # [id, "Nom"]
    if not partner:
        raise RuntimeError("Impossible de déterminer le partenaire (client) pour cet utilisateur.")

    partner_id = partner[0]

    # 2) construire les valeurs de la commande
    vals = {
        "partner_id": partner_id,
        "order_line": [
            [0, 0, {
                "product_id": int(product_id),
                "product_uom_qty": float(quantity),
            }]
        ],
    }

    order_id = _call_kw(
        model=ORDER_MODEL,
        method="create",
        args=[[vals]],
        kwargs={},
        session_id=session_id
    )

    return order_id


def search_orders_paginated(db, uid, session_id, limit, offset):
    """
    Retourne (records, total) pour les commandes clients (sale.order), avec pagination.
    """
    domain = []  # toutes les commandes

    total = _call_kw(
        model=ORDER_MODEL,
        method="search_count",
        args=[domain],
        kwargs={},
        session_id=session_id
    )

    # Pour sale.order, on récupère par exemple :
    # - name         : référence
    # - partner_id   : client (Many2one)
    # - amount_total : montant total
    records = _call_kw(
        model=ORDER_MODEL,
        method="search_read",
        args=[domain, ["name", "partner_id", "amount_total"]],
        kwargs={"limit": limit, "offset": offset},
        session_id=session_id
    )

    return records, total
