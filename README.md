# Aymen Shop - Flask E-Commerce App

A dynamic e-commerce web application for **Aymen Shop**, built with Flask, SQLite, and a futuristic design.

## Features
- **Dynamic Product Listing**: Products are fetched from a SQLite database.
- **Shopping Cart**: Add/Remove items with session-based cart management.
- **Admin Panel**: Add new products via a web form (`/admin`).
- **Responsive Design**: Mobile-friendly futuristic UI with neon aesthetics.
- **Currency**: All prices in Algerian Dinar (DZD).

## Setup & Run

1.  **Install Dependencies**:
    ```bash
    pip install flask flask-sqlalchemy
    ```

2.  **Run the Application**:
    ```bash
    python app.py
    ```

3.  **Open in Browser**:
    Go to `http://127.0.0.1:5000`

## Project Structure
- `app.py`: Main Flask application and database models.
- `templates/`: HTML templates (Jinja2).
- `static/`: CSS, JS, and Images.
- `shop.db`: SQLite database (created automatically on first run).
