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
def test_unauthenticated_access(client):
    protected_routes = [
        "/dashboard",
        "/my-orders",
        "/admin",
        "/admin/add-item",
        "/admin/manage-items",
        "/admin/edit-item/1",
        "/admin/orders"
    ]

    for route in protected_routes:
        response = client.get(route)

        assert response.status_code == 302
        assert "/login" in response.location
def test_role_based_access_control(client):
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
    assert login_response.location == "/dashboard"
    assert client.get("/dashboard").status_code == 200

    admin_routes = [
        "/admin",
        "/admin/add-item",
        "/admin/manage-items",
        "/admin/edit-item/1",
        "/admin/orders"
    ]

    for route in admin_routes:
        response = client.get(route)
        assert response.status_code == 403

    response = client.post("/admin/add-item", data={
        "name": "Burger",
        "price": "5.00",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 403

    with app.app_context():
        items = db.session.execute(
            db.select(MenuItem)
        ).scalars().all()

        assert len(items) == 0
def test_customer_order_isolation(client):
    with app.app_context():
        customer1 = User(
            username="customer_one",
            password_hash=generate_password_hash("Test@12345"),
            role="customer"
        )

        customer2 = User(
            username="customer_two",
            password_hash=generate_password_hash("Test@12345"),
            role="customer"
        )

        burger = MenuItem(name="Burger", price=5.0)
        pizza = MenuItem(name="Pizza", price=8.0)

        db.session.add_all([customer1, customer2, burger, pizza])
        db.session.commit()

        order1 = Order(
            user_id=customer1.id,
            menu_item_id=burger.id,
            quantity=2,
            total_price=10.0
        )

        order2 = Order(
            user_id=customer2.id,
            menu_item_id=pizza.id,
            quantity=3,
            total_price=24.0
        )

        db.session.add_all([order1, order2])
        db.session.commit()

    response = client.post("/login", data={
        "username": "customer_one",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302

    response = client.get("/my-orders")

    assert response.status_code == 200
    assert b"Burger" in response.data
    assert b"Pizza" not in response.data

    response = client.post("/logout", data={
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200

    response = client.post("/login", data={
        "username": "customer_two",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 302

    response = client.get("/my-orders")

    assert response.status_code == 200
    assert b"Pizza" in response.data
    assert b"Burger" not in response.data
def test_csrf_protection(client):
    response = client.post("/register", data={
        "username": "csrf_customer",
        "password": "Test@12345"
    })

    assert response.status_code == 400

    get_csrf_token(client)

    response = client.post("/register", data={
        "username": "csrf_customer",
        "password": "Test@12345",
        "csrf_token": "invalid_token"
    })

    assert response.status_code == 400

    with app.app_context():
        user = db.session.execute(
            db.select(User).filter_by(username="csrf_customer")
        ).scalar_one_or_none()

        assert user is None

    response = client.post("/register", data={
        "username": "csrf_customer",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200
    assert b"Registration successful!" in response.data
def test_invalid_input_rejection(client):
    invalid_inputs = [
        ("test_customer", "12345"),
        ("test_customer", "Test@12345678"),
        ("customer@123", "Test@12345"),
        ("a" * 21, "Test@12345"),
        ("", "Test@12345"),
        ("test_customer", "")
    ]

    for username, password in invalid_inputs:
        response = client.post("/register", data={
            "username": username,
            "password": password,
            "csrf_token": get_csrf_token(client)
        })

        assert response.status_code == 400

    with app.app_context():
        users = db.session.execute(
            db.select(User)
        ).scalars().all()

        assert len(users) == 0
def test_sql_injection_prevention(client):
    with app.app_context():
        user = User(
            username="test_customer",
            password_hash=generate_password_hash("Test@12345"),
            role="customer"
        )

        db.session.add(user)
        db.session.commit()

    response = client.post("/login", data={
        "username": "' OR '1'='1' --",
        "password": "invalid_password",
        "csrf_token": get_csrf_token(client)
    })
    print("Response status:", response.status_code)
    print("Redirect location:", response.location)

    assert response.status_code == 401
    assert b"Invalid username or password" in response.data

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location

    with app.app_context():
        users = db.session.execute(
            db.select(User)
        ).scalars().all()

        assert len(users) == 1
        assert users[0].username == "test_customer"
def test_price_manipulation_prevention(client):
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
        "total_price": "0.01",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 200

    with app.app_context():
        order = db.session.execute(
            db.select(Order)
        ).scalar_one()

        assert order.quantity == 2
        assert order.total_price == 10.0
def test_protected_deletion(client):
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

        item = MenuItem(name="Burger", price=5.0)

        db.session.add_all([admin, customer, item])
        db.session.commit()

        order = Order(
            user_id=customer.id,
            menu_item_id=item.id,
            quantity=2,
            total_price=10.0
        )

        db.session.add(order)
        db.session.commit()

        item_id = item.id
        order_id = order.id

    login_response = client.post("/login", data={
        "username": "test_admin",
        "password": "Test@12345",
        "csrf_token": get_csrf_token(client)
    })

    assert login_response.status_code == 302

    response = client.post(f"/admin/delete-item/{item_id}", data={
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 409
    assert b"Cannot delete food item with existing orders" in response.data

    with app.app_context():
        assert db.session.get(MenuItem, item_id) is not None
        assert db.session.get(Order, order_id) is not None
def test_security_headers(client):
    response = client.get("/")

    assert response.status_code == 200

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"

    csp = response.headers["Content-Security-Policy"]

    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "form-action 'self'" in csp
    assert "base-uri 'self'" in csp
    assert "object-src 'none'" in csp
def test_invalid_login(client):
    with app.app_context():
        user = User(
            username="test_customer",
            password_hash=generate_password_hash("Test@12345"),
            role="customer"
        )

        db.session.add(user)
        db.session.commit()

    response = client.get("/login")
    assert response.status_code == 200

    response = client.post("/login", data={
        "username": "test_customer",
        "password": "Wrong@123",
        "csrf_token": get_csrf_token(client)
    })

    assert response.status_code == 401
    assert b"Invalid username or password" in response.data

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location