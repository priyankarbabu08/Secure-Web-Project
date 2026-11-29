from app import app, db, User, MenuItem, Order
from flask_wtf.csrf import generate_csrf
from flask import session
from werkzeug.security import check_password_hash
from werkzeug.security import generate_password_hash


def get_csrf_token(client):
    with client.session_transaction() as test_session:
        existing_token = test_session.get("csrf_token")

    with app.test_request_context():
        if existing_token:
            session["csrf_token"] = existing_token

        token = generate_csrf()
        raw_token = session["csrf_token"]

    with client.session_transaction() as test_session:
        test_session["csrf_token"] = raw_token

    return token


def test_database_isolation(client):
    with app.app_context():
        assert db.engine.url.database == ":memory:"

    print("Isolated test database verified")


def test_public_menu(client):
    response = client.get("/")
    assert response.status_code == 200


def test_customer_registration(client):
    response = client.post("/register", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200
    assert b"Registration successful!" in response.data

    with app.app_context():
        user = db.session.execute(
            db.select(User).filter_by(username="test_customer")
        ).scalar_one_or_none()

        assert user is not None
        assert user.role == "customer"
        assert user.password_hash != "Test@12345"
        assert check_password_hash(user.password_hash, "Test@12345")


def test_customer_login(client):
    client.post("/register", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    response = client.post("/login", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302
    assert response.location == "/dashboard"

    response = client.get("/dashboard")
    assert response.status_code == 200


def test_customer_logout(client):
    client.post("/register", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    login_response = client.post("/login", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302
    assert client.get("/dashboard").status_code == 200

    response = client.post("/logout", data={
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200
    assert b"Logout successful!" in response.data

    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.location


def test_food_ordering(client):
    with app.app_context():
        item = MenuItem(name="Burger", price=5.0)
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    client.post("/register", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    login_response = client.post("/login", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.post(f"/order/{item_id}", data={
        "quantity": 2,
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200
    assert b"Order placed successfully!" in response.data

    with app.app_context():
        order = db.session.execute(
            db.select(Order)
        ).scalar_one()

        assert order.quantity == 2
        assert order.total_price == 10.0
        assert order.menu_item_id == item_id


def test_customer_order_history(client):
    with app.app_context():
        item = MenuItem(name="Pizza", price=8.0)
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    client.post("/register", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    login_response = client.post("/login", data={
        "username": "test_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    order_response = client.post(f"/order/{item_id}", data={
        "quantity": 2,
        "csrf_token": get_csrf_token(client)
    })

    assert order_response.status_code == 200

    response = client.get("/my-orders")

    assert response.status_code == 200
    assert b"Pizza" in response.data
    assert b"16.00" in response.data


def test_admin_login(client):
    with app.app_context():
        admin = User(
            username="test_admin",
            password_hash=generate_password_hash("Test@12345"),
            role="admin"
        )

        db.session.add(admin)
        db.session.commit()

    response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302
    assert response.location == "/admin"

    response = client.get("/admin")
    assert response.status_code == 200


def test_add_food_item(client):
    with app.app_context():
        admin = User(
            username="test_admin",
            password_hash=generate_password_hash("Test@12345"),
            role="admin"
        )

        db.session.add(admin)
        db.session.commit()

    login_response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.post("/admin/add-item", data={
        "name": "French Fries",
        "price": "4.00",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302

    with app.app_context():
        item = db.session.execute(
            db.select(MenuItem).filter_by(name="French Fries")
        ).scalar_one_or_none()

        assert item is not None
        assert item.price == 4.0


def test_edit_food_item(client):
    with app.app_context():
        admin = User(
            username="test_admin",
            password_hash=generate_password_hash("Test@12345"),
            role="admin"
        )

        item = MenuItem(name="Burger", price=5.0)

        db.session.add(admin)
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    login_response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.post(f"/admin/edit-item/{item_id}", data={
        "name": "Cheese Burger",
        "price": "6.00",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302

    with app.app_context():
        item = db.session.get(MenuItem, item_id)

        assert item is not None
        assert item.name == "Cheese Burger"
        assert item.price == 6.0

        items = db.session.execute(
            db.select(MenuItem)
        ).scalars().all()

        assert len(items) == 1


def test_delete_food_item(client):
    with app.app_context():
        admin = User(
            username="test_admin",
            password_hash=generate_password_hash("Test@12345"),
            role="admin"
        )

        item = MenuItem(name="Sandwich", price=4.0)

        db.session.add(admin)
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    login_response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.post(f"/admin/delete-item/{item_id}", data={
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302

    with app.app_context():
        deleted_item = db.session.get(MenuItem, item_id)

        assert deleted_item is None


def test_admin_order_view(client):
    with app.app_context():
        admin = User(
            username="test_admin",
            password_hash=generate_password_hash("Test@12345"),
            role="admin"
        )

        customer = User(
            username="test_customer",
            password_hash=generate_password_hash("Test@12345"),
            role="customer"
        )

        item = MenuItem(name="Pizza", price=8.0)

        db.session.add_all([admin, customer, item])
        db.session.commit()

        order = Order(
            user_id=customer.id,
            menu_item_id=item.id,
            quantity=2,
            total_price=16.0
        )

        db.session.add(order)
        db.session.commit()

    login_response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.get("/admin/orders")

    assert response.status_code == 200
    assert b"test_customer" in response.data
    assert b"Pizza" in response.data
    assert b"16.00" in response.data