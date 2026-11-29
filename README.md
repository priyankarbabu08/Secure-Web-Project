# Secure Restaurant Food Ordering System

## Project Overview

The Secure Restaurant Food Ordering System is a web application developed using Python Flask and SQLite. It allows customers to view food items, place orders and access their order history. Administrators can manage food items and view customer orders.

The project focuses on secure web development, authentication, authorization, input validation and database integrity.

## Technologies Used

- Python 3.13.18
- Flask
- SQLite
- SQLAlchemy
- Flask-Login
- Flask-WTF
- HTML
- pytest
- Bandit
- Git and GitHub

## Application Features

### Guest

- View the restaurant menu
- Register a customer account
- Login

### Customer

- Secure registration and login
- View available food items
- Place food orders
- View personal order history
- Logout

### Administrator

- Secure administrator login
- Add food items
- View food items
- Update food items
- Delete food items
- View all customer orders
- Logout

## Security Features

- Secure password hashing using scrypt
- Role-based access control (RBAC)
- Cross-Site Request Forgery (CSRF) protection
- SQL injection mitigation using SQLAlchemy ORM
- Server-side input validation
- Secure session configuration
- Environment-based secret key management
- Ownership-based order access control
- Server-side price calculation
- Protected deletion of referenced food items
- Database foreign key enforcement
- HTTP security headers
- Request size restriction
- Disabled Flask debug mode

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/priyankarbabu08/Secure-Web-Project.git
cd Secure-Web-Project
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the application secret key

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

The secret key is configured through an environment variable and is not stored in the application source code.

### 5. Initialize the database

```bash
python
```

```python
from app import app, db

with app.app_context():
    db.create_all()

exit()
```

### 6. Create an administrator account

```bash
python
```

```python
from app import app, db, User
from werkzeug.security import generate_password_hash
from getpass import getpass

with app.app_context():
    admin = User(
        username="admin",
        password_hash=generate_password_hash(getpass("Admin password: ")),
        role="admin"
    )
    db.session.add(admin)
    db.session.commit()

exit()
```

Perform this step once for a newly initialized database.

### 7. Run the application

```bash
python app.py
```

Open the application in a web browser:

http://127.0.0.1:5000/

The administrator can populate the food menu using the administration dashboard. Customers can create accounts using the registration page.

## Database Design

The application uses three database tables:

- User — stores user accounts, password hashes and roles.
- MenuItem — stores food item names and prices.
- Order — stores customer orders, quantities and calculated total prices.

Foreign key constraints maintain relationships between users, menu items and orders.

## Application Testing

### Functional and Security Testing

Run the automated test suite:

```bash
python -m pytest tests/test_app.py -v
```

Testing results:

| Testing Category | Passed | Failed |
|---|---:|---:|
| Functional Testing | 12 | 0 |
| Security Testing | 10 | 0 |
| Total | 22 | 0 |

Automated tests use an isolated in-memory SQLite database to prevent modifications to the application database.

### Static Application Security Testing

Run Bandit:

```bash
python -m bandit app.py
```

SAST results:

- Total lines scanned: 245
- High-severity findings: 0
- Medium-severity findings: 0
- Low-severity findings: 0
- Lines skipped: 0

No security issues were identified by Bandit within the scanned source file.

## Security Limitations

- The application is intended for local academic demonstration.
- HTTPS deployment is not implemented.
- Secure cookies can be enabled through the HTTPS_ENABLED environment variable when deployed behind HTTPS.
- Login rate limiting is not implemented.
- The current password length policy is limited to 8–12 characters.
- Automated testing and static analysis do not guarantee the absence of all vulnerabilities.

## Version Control

Git and GitHub are used to maintain the development history, security improvements, testing and documentation.

## Conclusion

The Secure Restaurant Food Ordering System demonstrates the implementation of secure web development principles through authentication, role-based authorization, input validation, database integrity and security testing.