# 🛒 ShopEase – Django E-Commerce Website

ShopEase is a full-stack e-commerce web application built using Django. It allows users to browse products, manage shopping carts, place orders, and track their purchases.

## 🚀 Features

- User Registration and Login
- Product Listing with Images
- Product Categories
- Product Details
- Shopping Cart
- Update Product Quantities
- Remove Products from Cart
- Checkout System
- Cash on Delivery
- Simulated Online Payment
- Order History
- Order Details
- Order Cancellation
- Automatic Stock Management
- Admin Order Management

## 🛠️ Technologies Used

- Python
- Django
- HTML
- CSS
- JavaScript
- SQLite

## ⚙️ Installation and Setup

1. Clone the repository:

   ```bash
   git clone YOUR_GITHUB_REPOSITORY_URL
   ```

2. Navigate to the project folder:

   ```bash
   cd Simple-Ecommerce-Store
   ```

3. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

4. Activate the virtual environment on Windows:

   ```bash
   venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt

# Create your private environment file
Copy-Item .env.example .env

# Generate a new Django secret key
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```


6. Apply migrations:

   ```bash
   python manage.py migrate
   ```

7. Start the development server:

   ```bash
   python manage.py runserver
   ```

8. Open your browser:

   ```text
   http://127.0.0.1:8000/
   ```

## 💳 Payment Information

The online payment feature is simulated for demonstration purposes. No real payments are processed.

## 👨‍💻 Developer

Developed as a full-stack Django e-commerce project.