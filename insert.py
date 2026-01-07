from app import db, Category, Product, app

with app.app_context():
    # on s'assure que les tables existent
    db.create_all()

    # si des catégories existent déjà, on ne réinsère pas les données
    if Category.query.first():
        print("Données déjà présentes, aucun seed nécessaire.")
    else:
        # Création des catégories
        music = Category(name="music")
        anime = Category(name="anime")
        books = Category(name="books")

        db.session.add_all([music, anime, books])
        db.session.commit()

        # Création des produits
        p1 = Product(name="Product A", price=100, image="book1.png",  category_id=books.id)
        p2 = Product(name="Product B", price=200, image="anime1.png", category_id=anime.id)
        p3 = Product(name="Product C", price=300, image="music1.png", category_id=music.id)
        p4 = Product(name="Product D", price=150, image="book2.png",  category_id=books.id)
        p5 = Product(name="Product E", price=250, image="anime2.png", category_id=anime.id)
        p6 = Product(name="Product F", price=350, image="music2.png", category_id=music.id)
        p7 = Product(name="Product G", price=120, image="book3.png",  category_id=books.id)
        p8 = Product(name="Product H", price=270, image="anime3.png", category_id=anime.id)
        p9 = Product(name="Product I", price=160, image="music3.png", category_id=music.id)

        db.session.add_all([p1, p2, p3, p4, p5, p6, p7, p8, p9])
        db.session.commit()

        print("Données insérées")
