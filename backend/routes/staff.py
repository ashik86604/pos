from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")

@staff_bp.route("/")
def manage_staff():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
        
    try:
        res = supabase.table("store_users").select("*").execute()
        staff_list = res.data
    except Exception as e:
        flash(f"Failed to fetch staff data: {str(e)}", "danger")
        staff_list = []
        
    return render_template("staff.html", staff_list=staff_list)

@staff_bp.route("/add", methods=["POST"])
def add_staff():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        flash("Access Denied: Admins only.", "danger")
        return redirect(url_for("auth.dashboard"))
        
    email = request.form.get("email")
    try:
        # Check if email is already in the whitelist
        check = supabase.table("store_users").select("*").eq("email", email).execute()
        if check.data:
            flash("That email is already registered or whitelisted.", "warning")
            return redirect(url_for("staff.manage_staff"))
            
        # Add to whitelist
        supabase.table("store_users").insert({"email": email, "role": "Staff"}).execute()
        flash("Staff member invited! They can now sign up on the login page.", "success")
    except Exception as e:
        flash(f"Failed to invite staff: {str(e)}", "danger")
        
    return redirect(url_for("staff.manage_staff"))

@staff_bp.route("/delete/<string:email>", methods=["POST"])
def remove_staff(email):
    if "user" not in session:
        return redirect(url_for("auth.login"))
    if session.get("user", {}).get("role") != "Admin":
        return redirect(url_for("auth.dashboard"))
        
    try:
        # Prevent admin from deleting themselves
        if email == session["user"]["email"]:
            flash("You cannot remove your own Admin account.", "danger")
        else:
            supabase.table("store_users").delete().eq("email", email).execute()
            flash("Staff access revoked successfully.", "success")
    except Exception as e:
        flash(f"Failed to remove staff: {str(e)}", "danger")
        
    return redirect(url_for("staff.manage_staff"))
