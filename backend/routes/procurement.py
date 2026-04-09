from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

procurement_bp = Blueprint("procurement", __name__, url_prefix="/procurement")

@procurement_bp.route("/")
def list_procurements():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    try:
        # Load procurements
        proc_res = supabase.table("procurements").select("*, suppliers(name), products(name)").order("created_at", desc=True).execute()
        procurements = proc_res.data
        
        # Load products & suppliers for the dropdown
        prod_res = supabase.table("products").select("id, name").order("name").execute()
        sup_res = supabase.table("suppliers").select("id, name").order("name").execute()
        products = prod_res.data
        suppliers = sup_res.data
    except Exception as e:
        flash(f"Failed to load procurements: {str(e)}", "danger")
        procurements = []
        products = []
        suppliers = []
        
    return render_template("procurement.html", procurements=procurements, products=products, suppliers=suppliers)

@procurement_bp.route("/add", methods=["POST"])
def add_procurement():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
    
    supplier_id = request.form.get("supplier_id")
    product_id = request.form.get("product_id")
    quantity = int(request.form.get("quantity", 0))
    total_cost = float(request.form.get("total_cost", 0))
    
    if quantity <= 0 or total_cost <= 0:
        flash("Quantity and Total Cost must be greater than zero.", "warning")
        return redirect(url_for("procurement.list_procurements"))

    try:
        # 1. Record Procurement
        data = {
            "supplier_id": supplier_id,
            "product_id": product_id,
            "quantity": quantity,
            "total_cost": total_cost
        }
        supabase.table("procurements").insert(data).execute()
        
        # 2. Update stock of the product automatically
        prod_res = supabase.table("products").select("stock").eq("id", product_id).execute()
        if prod_res.data:
            current_stock = prod_res.data[0]["stock"]
            new_stock = current_stock + quantity
            supabase.table("products").update({"stock": new_stock}).eq("id", product_id).execute()
            
        flash("Procurement added and stock updated successfully!", "success")
    except Exception as e:
        flash(f"Failed to process procurement: {str(e)}", "danger")
        
    return redirect(url_for("procurement.list_procurements"))
