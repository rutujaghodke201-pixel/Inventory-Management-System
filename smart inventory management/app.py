from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from werkzeug.utils import secure_filename

import os

from db import get_connection


app = Flask(__name__)

app.secret_key = "smart_inventory_secret"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# =====================================================
# LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":

            session["user"] = username

            return redirect("/")

        flash("Invalid Username or Password")

    return render_template("login.html")


# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# =====================================================
# DASHBOARD
# =====================================================

@app.route("/")
def dashboard():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM suppliers")
    total_suppliers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM products WHERE quantity < 10")
    low_stock = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(quantity) FROM products")
    total_quantity = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(price * quantity) FROM products")
    total_value = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(total) FROM sales")
    total_sales = cursor.fetchone()[0] or 0

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        total_products=total_products,
        total_customers=total_customers,
        total_suppliers=total_suppliers,
        low_stock=low_stock,
        total_quantity=total_quantity,
        total_value=total_value,
        total_sales=total_sales
    )

# =====================================================
# PRODUCTS
# =====================================================

@app.route("/products")
def products():

    if "user" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if search:

        cursor.execute("""
            SELECT *
            FROM products
            WHERE product_name LIKE %s
               OR category LIKE %s
               OR supplier LIKE %s
        """, (

            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"

        ))

    else:

        cursor.execute("""
            SELECT *
            FROM products
            ORDER BY id DESC
        """)

    products = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "products.html",
        products=products,
        search=search
    )


# =====================================================
# ADD PRODUCT
# =====================================================

@app.route("/add-product", methods=["GET", "POST"])
def add_product():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        product_name = request.form["product_name"]
        category = request.form["category"]
        price = request.form["price"]
        quantity = request.form["quantity"]
        supplier = request.form["supplier"]

        image_name = ""

        if "image" in request.files:

            image = request.files["image"]

            if image.filename != "":

                image_name = secure_filename(image.filename)

                image.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        image_name
                    )
                )

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO products
            (
                product_name,
                category,
                price,
                quantity,
                supplier,
                image
            )
            VALUES(%s,%s,%s,%s,%s,%s)
        """, (

            product_name,
            category,
            price,
            quantity,
            supplier,
            image_name

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Product Added Successfully")

        return redirect("/products")

    return render_template("add_product.html")


# =====================================================
# DELETE PRODUCT
# =====================================================

@app.route("/delete/<int:id>")
def delete_product(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM products WHERE id=%s",
        (id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    flash("Product Deleted Successfully")

    return redirect("/products")

# =====================================================
# EDIT PRODUCT
# =====================================================

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_product():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM products WHERE id=%s",
        (id,)
    )

    product = cursor.fetchone()

    if request.method == "POST":

        product_name = request.form["product_name"]
        category = request.form["category"]
        price = request.form["price"]
        quantity = request.form["quantity"]
        supplier = request.form["supplier"]

        image_name = product["image"]

        if "image" in request.files:

            image = request.files["image"]

            if image.filename != "":

                image_name = secure_filename(image.filename)

                image.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        image_name
                    )
                )

        cursor.execute("""
            UPDATE products
            SET
                product_name=%s,
                category=%s,
                price=%s,
                quantity=%s,
                supplier=%s,
                image=%s
            WHERE id=%s
        """, (

            product_name,
            category,
            price,
            quantity,
            supplier,
            image_name,
            id

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Product Updated Successfully")

        return redirect("/products")

    cursor.close()
    conn.close()

    return render_template(
        "edit_product.html",
        product=product
    )


# =====================================================
# SALES
# =====================================================

@app.route("/sales", methods=["GET", "POST"])
def sales():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        product_id = int(request.form["product_id"])
        quantity = int(request.form["quantity"])

        cursor.execute(
            "SELECT * FROM products WHERE id=%s",
            (product_id,)
        )

        product = cursor.fetchone()

        if product and product["quantity"] >= quantity:

            total = product["price"] * quantity

            cursor.execute("""
                INSERT INTO sales
                (product_id, quantity, total)
                VALUES(%s,%s,%s)
            """, (

                product_id,
                quantity,
                total

            ))

            cursor.execute("""
                UPDATE products
                SET quantity = quantity-%s
                WHERE id=%s
            """, (

                quantity,
                product_id

            ))

            conn.commit()

            flash("Sale Completed Successfully")

            return redirect("/sales-history")

        flash("Insufficient Stock")

    cursor.execute("SELECT * FROM products")

    products = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "sales.html",
        products=products
    )


# =====================================================
# SALES HISTORY
# =====================================================

@app.route("/sales-history")
def sales_history():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""

        SELECT

        sales.id,
        products.product_name,
        sales.quantity,
        sales.total,
        sales.sale_date

        FROM sales

        JOIN products

        ON sales.product_id = products.id

        ORDER BY sales.id DESC

    """)

    sales = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "sales_history.html",
        sales=sales
    )

# =====================================================
# CUSTOMERS
# =====================================================

@app.route("/customers")
def customers():

    if "user" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if search:

        cursor.execute("""
            SELECT *
            FROM customers
            WHERE customer_name LIKE %s
               OR phone LIKE %s
               OR email LIKE %s
        """, (

            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"

        ))

    else:

        cursor.execute("""
            SELECT *
            FROM customers
            ORDER BY id DESC
        """)

    customers = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "customers.html",
        customers=customers,
        search=search
    )


# =====================================================
# ADD CUSTOMER
# =====================================================

@app.route("/add-customer", methods=["GET", "POST"])
def add_customer():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO customers
            (
                customer_name,
                phone,
                email,
                address
            )
            VALUES(%s,%s,%s,%s)
        """, (

            request.form["customer_name"],
            request.form["phone"],
            request.form["email"],
            request.form["address"]

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Customer Added Successfully")

        return redirect("/customers")

    return render_template("add_customer.html")


# =====================================================
# EDIT CUSTOMER
# =====================================================

@app.route("/edit-customer/<int:id>", methods=["GET", "POST"])
def edit_customer(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        cursor.execute("""
            UPDATE customers
            SET
                customer_name=%s,
                phone=%s,
                email=%s,
                address=%s
            WHERE id=%s
        """, (

            request.form["customer_name"],
            request.form["phone"],
            request.form["email"],
            request.form["address"],
            id

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Customer Updated Successfully")

        return redirect("/customers")

    cursor.execute(
        "SELECT * FROM customers WHERE id=%s",
        (id,)
    )

    customer = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        "edit_customer.html",
        customer=customer
    )


# =====================================================
# DELETE CUSTOMER
# =====================================================

@app.route("/delete-customer/<int:id>")
def delete_customer(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM customers WHERE id=%s",
        (id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    flash("Customer Deleted Successfully")

    return redirect("/customers")

# =====================================================
# SUPPLIERS
# =====================================================

@app.route("/suppliers")
def suppliers():

    if "user" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if search:

        cursor.execute("""
            SELECT *
            FROM suppliers
            WHERE supplier_name LIKE %s
               OR phone LIKE %s
               OR email LIKE %s
        """, (

            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"

        ))

    else:

        cursor.execute("""
            SELECT *
            FROM suppliers
            ORDER BY id DESC
        """)

    suppliers = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "suppliers.html",
        suppliers=suppliers,
        search=search
    )


# =====================================================
# ADD SUPPLIER
# =====================================================

@app.route("/add-supplier", methods=["GET", "POST"])
def add_supplier():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO suppliers
            (
                supplier_name,
                phone,
                email,
                address
            )
            VALUES(%s,%s,%s,%s)
        """, (

            request.form["supplier_name"],
            request.form["phone"],
            request.form["email"],
            request.form["address"]

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Supplier Added Successfully")

        return redirect("/suppliers")

    return render_template("add_supplier.html")


# =====================================================
# EDIT SUPPLIER
# =====================================================

@app.route("/edit-supplier/<int:id>", methods=["GET","POST"])
def edit_supplier(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        cursor.execute("""
            UPDATE suppliers
            SET
                supplier_name=%s,
                phone=%s,
                email=%s,
                address=%s
            WHERE id=%s
        """, (

            request.form["supplier_name"],
            request.form["phone"],
            request.form["email"],
            request.form["address"],
            id

        ))

        conn.commit()

        cursor.close()
        conn.close()

        flash("Supplier Updated Successfully")

        return redirect("/suppliers")

    cursor.execute(
        "SELECT * FROM suppliers WHERE id=%s",
        (id,)
    )

    supplier = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        "edit_supplier.html",
        supplier=supplier
    )


# =====================================================
# DELETE SUPPLIER
# =====================================================

@app.route("/delete-supplier/<int:id>")
def delete_supplier(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM suppliers WHERE id=%s",
        (id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    flash("Supplier Deleted Successfully")

    return redirect("/suppliers")


# =====================================================
# PURCHASES
# =====================================================

@app.route("/purchases")
def purchases():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            purchases.id,
            suppliers.supplier_name,
            products.product_name,
            purchases.quantity,
            purchases.cost,
            purchases.purchase_date
        FROM purchases
        JOIN suppliers
            ON purchases.supplier_id = suppliers.id
        JOIN products
            ON purchases.product_id = products.id
        ORDER BY purchases.id DESC
    """)

    purchases = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "purchases.html",
        purchases=purchases
    )


# =====================================================
# ADD PURCHASE
# =====================================================

@app.route("/add-purchase", methods=["GET","POST"])
def add_purchase():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        supplier_id = request.form["supplier_id"]
        product_id = request.form["product_id"]
        quantity = int(request.form["quantity"])
        cost = request.form["cost"]

        cursor.execute("""
            INSERT INTO purchases
            (
                supplier_id,
                product_id,
                quantity,
                cost
            )
            VALUES(%s,%s,%s,%s)
        """, (

            supplier_id,
            product_id,
            quantity,
            cost

        ))

        cursor.execute("""
            UPDATE products
            SET quantity = quantity + %s
            WHERE id=%s
        """, (

            quantity,
            product_id

        ))

        conn.commit()

        flash("Purchase Added Successfully")

        return redirect("/purchases")

    cursor.execute("SELECT * FROM suppliers")
    suppliers = cursor.fetchall()

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "add_purchase.html",
        suppliers=suppliers,
        products=products
    )

# =====================================================
# INVOICE
# =====================================================

@app.route("/invoice", methods=["GET", "POST"])
def invoice():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        customer_id = request.form["customer_id"]
        product_id = request.form["product_id"]
        quantity = int(request.form["quantity"])

        cursor.execute(
            "SELECT * FROM products WHERE id=%s",
            (product_id,)
        )

        product = cursor.fetchone()

        if product and product["quantity"] >= quantity:

            total = product["price"] * quantity

            cursor.execute("""
                INSERT INTO invoices
                (customer_id,total)
                VALUES(%s,%s)
            """, (

                customer_id,
                total

            ))

            invoice_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO invoice_items
                (
                    invoice_id,
                    product_id,
                    quantity,
                    price
                )
                VALUES(%s,%s,%s,%s)
            """, (

                invoice_id,
                product_id,
                quantity,
                product["price"]

            ))

            cursor.execute("""
                UPDATE products
                SET quantity = quantity-%s
                WHERE id=%s
            """, (

                quantity,
                product_id

            ))

            conn.commit()

            flash("Invoice Generated Successfully")

            return redirect("/invoice")

        flash("Not enough stock available.")

    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "invoice.html",
        customers=customers,
        products=products
    )


# =====================================================
# REPORTS
# =====================================================

@app.route("/reports")
def reports():

    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM suppliers")
    total_suppliers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM sales")
    total_sales_count = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(total) FROM sales")
    total_sales_amount = cursor.fetchone()[0] or 0

    cursor.close()
    conn.close()

    return render_template(
        "reports.html",
        total_products=total_products,
        total_customers=total_customers,
        total_suppliers=total_suppliers,
        total_sales_count=total_sales_count,
        total_sales_amount=total_sales_amount
    )


# =====================================================
# ERROR PAGE
# =====================================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template("404.html"), 404


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )