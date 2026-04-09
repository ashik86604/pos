from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

customers_bp = Blueprint("customers", __name__, url_prefix="/customers")

@customers_bp.route("/")
def list_customers():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    try:
        res = supabase.table("customers").select("*").order("id").execute()
        customers = res.data
    except Exception as e:
        flash(f"Failed to fetch customers: {str(e)}", "danger")
        customers = []
    return render_template("customers.html", customers=customers)

@customers_bp.route("/add", methods=["POST"])
def add_customer():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    
    name = request.form.get("name")
    phone = request.form.get("phone")
    email = request.form.get("email")
    address = request.form.get("address")
    
    try:
        data = {"name": name, "phone": phone, "email": email, "address": address}
        supabase.table("customers").insert(data).execute()
        flash("Customer added successfully", "success")
    except Exception as e:
        flash(f"Failed to add customer: {str(e)}", "danger")
        
    return redirect(url_for("customers.list_customers"))
