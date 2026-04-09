from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

suppliers_bp = Blueprint("suppliers", __name__, url_prefix="/suppliers")

@suppliers_bp.route("/")
def list_suppliers():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    try:
        res = supabase.table("suppliers").select("*").order("id").execute()
        suppliers = res.data
    except Exception as e:
        flash(f"Failed to fetch suppliers: {str(e)}", "danger")
        suppliers = []
    return render_template("suppliers.html", suppliers=suppliers)

@suppliers_bp.route("/add", methods=["POST"])
def add_supplier():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    
    name = request.form.get("name")
    contact_email = request.form.get("contact_email")
    phone = request.form.get("phone")
    
    try:
        data = {"name": name, "contact_email": contact_email, "phone": phone}
        supabase.table("suppliers").insert(data).execute()
        flash("Supplier added successfully", "success")
    except Exception as e:
        flash(f"Failed to add supplier: {str(e)}", "danger")
        
    return redirect(url_for("suppliers.list_suppliers"))
