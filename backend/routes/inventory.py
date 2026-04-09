from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

inventory_bp = Blueprint("inventory", __name__, url_prefix="/inventory")

@inventory_bp.route("/")
def list_products():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    try:
        res = supabase.table("products").select("*").order("id").execute()
        products = res.data
    except Exception as e:
        flash(f"Failed to fetch products: {str(e)}", "danger")
        products = []
    return render_template("inventory.html", products=products)

@inventory_bp.route("/add", methods=["POST"])
def add_product():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    
    name = request.form.get("name")
    sku = request.form.get("sku")
    category = request.form.get("category")
    cost_price = request.form.get("cost_price", 0)
    price = request.form.get("price", 0)
    stock = request.form.get("stock", 0)
    
    try:
        data = {
            "name": name, 
            "sku": sku, 
            "category": category, 
            "cost_price": float(cost_price), 
            "price": float(price), 
            "stock": int(stock)
        }
        supabase.table("products").insert(data).execute()
        flash("Product added successfully", "success")
    except Exception as e:
        flash(f"Failed to add product: {str(e)}", "danger")
        
    return redirect(url_for("inventory.list_products"))

@inventory_bp.route("/delete/<string:prod_id>", methods=["POST"])
def delete_product(prod_id):
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    
    try:
        supabase.table("products").delete().eq("id", prod_id).execute()
        flash("Product deleted successfully", "success")
    except Exception as e:
        flash(f"Failed to delete product: {str(e)}", "danger")
        
    return redirect(url_for("inventory.list_products"))

@inventory_bp.route("/update_stock/<string:prod_id>", methods=["POST"])
def update_stock(prod_id):
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
        
    stock = request.form.get("stock")
    try:
        supabase.table("products").update({"stock": int(stock)}).eq("id", prod_id).execute()
        flash("Stock updated successfully", "success")
    except Exception as e:
        flash(f"Failed to update stock: {str(e)}", "danger")
        
    return redirect(url_for("inventory.list_products"))
