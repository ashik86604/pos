from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        try:
            # First, check if user is in our whitelist system
            whitelist_res = supabase.table("store_users").select("*").eq("email", email).execute()
            if not whitelist_res.data:
                flash("Your account is not authorized or has been removed by the Admin.", "danger")
                return redirect(url_for("auth.login"))

            res = supabase.auth.sign_in_with_password({"email": email, "password": password})
            session["user"] = {
                "id": res.user.id,
                "email": res.user.email,
                "role": whitelist_res.data[0]["role"] # strictly use role from DB, not metadata
            }
            return redirect(url_for("auth.dashboard"))
        except Exception as e:
            flash(f"Login failed: {str(e)}", "danger")
    return render_template("login.html")

@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        
        try:
            # Check if this is the first user ever
            users_res = supabase.table("store_users").select("*").execute()
            is_first_user = len(users_res.data) == 0
            
            role = "Staff"
            if is_first_user:
                role = "Admin"
                supabase.table("store_users").insert({"email": email, "role": role}).execute()
            else:
                # Check whitelist
                whitelist_res = supabase.table("store_users").select("*").eq("email", email).execute()
                if not whitelist_res.data:
                    flash("Signup Denied: You must be invited by the Admin to register an account.", "danger")
                    return redirect(url_for("auth.signup"))
                role = whitelist_res.data[0]["role"]

            res = supabase.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {"role": role}
                }
            })
            flash("Signup successful! You can now log in.", "success")
            return redirect(url_for("auth.login"))
        except Exception as e:
            flash(f"Signup failed: {str(e)}", "danger")
    return render_template("signup.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    try:
        supabase.auth.signOut()
    except Exception:
        pass
    return redirect(url_for("auth.login"))

@auth_bp.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    
    try:
        products_res = supabase.table("products").select("category, stock").execute()
        total_products = len(products_res.data) if products_res.data else 0
        
        # Prepare pie chart data
        categories = {}
        for p in products_res.data:
            cat = p.get("category") or "Uncategorized"
            categories[cat] = categories.get(cat, 0) + 1
        
        pie_labels = list(categories.keys())
        pie_data = list(categories.values())
        
        # Prepare bar chart data (last 7 days sales)
        # For simplicity, we just group by date prefix
        bills_res = supabase.table("bills").select("total_amount, created_at").execute()
        total_sales = sum([float(bill['total_amount']) for bill in bills_res.data]) if bills_res.data else 0
        
        sales_by_date = {}
        for b in bills_res.data:
            dt = b['created_at'][:10]
            sales_by_date[dt] = sales_by_date.get(dt, 0) + float(b['total_amount'])
            
        # Sort by date
        sorted_dates = sorted(sales_by_date.keys())[-7:] # take last 7
        bar_labels = sorted_dates
        bar_data = [sales_by_date[d] for d in sorted_dates]
        
    except Exception as e:
        total_products = 0
        total_sales = 0
        pie_labels = []
        pie_data = []
        bar_labels = []
        bar_data = []
        print("Error fetching stats:", e)

    return render_template("dashboard.html", 
                           total_products=total_products, 
                           total_sales=total_sales,
                           pie_labels=pie_labels,
                           pie_data=pie_data,
                           bar_labels=bar_labels,
                           bar_data=bar_data)
