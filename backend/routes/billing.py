import os
import smtplib
from email.message import EmailMessage
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from backend.supabase_client import supabase

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")

def send_invoice_email(customer_email, bill_data, items_data):
    if not customer_email:
        return
        
    smtp_server = os.environ.get("SMTP_SERVER")
    smtp_port = os.environ.get("SMTP_PORT")
    smtp_user = os.environ.get("SMTP_USER")
    smtp_password = os.environ.get("SMTP_PASSWORD")
    
    if not all([smtp_server, smtp_port, smtp_user, smtp_password]):
        print("SMTP credentials not configured. Skipping email sending.")
        return
        
    try:
        msg = EmailMessage()
        msg['Subject'] = f"Invoice #{bill_data['id']} from RetailManager"
        msg['From'] = smtp_user
        msg['To'] = customer_email
        
        # Build simple text email
        content = f"Thank you for your purchase!\n\nInvoice #{bill_data['id']}\n"
        content += "="*30 + "\n"
        for item in items_data:
            content += f"{item['name']} - Qty: {item['qty']} x Rs. {item['price']} = Rs. {item['total']}\n"
        content += "="*30 + "\n"
        content += f"Subtotal: Rs. {bill_data['subtotal']}\n"
        content += f"GST ({bill_data['gst_rate']}%): Rs. {bill_data['tax_amount']}\n"
        content += f"Grand Total: Rs. {bill_data['total_amount']}\n\n"
        content += "We hope to see you again!"
        
        msg.set_content(content)
        
        with smtplib.SMTP(smtp_server, int(smtp_port)) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
            
    except Exception as e:
        print("Error sending email:", e)

@billing_bp.route("/", methods=["GET", "POST"])
def pos():
    if "user" not in session:
        return redirect(url_for("auth.login"))
        
    if request.method == "POST":
        customer_id = request.form.get("customer_id")
        gst_rate = float(request.form.get("gst_rate", 18))
        send_email_flag = request.form.get("send_email") == "on"
        
        p_ids = request.form.getlist("product_ids")
        p_qtys = request.form.getlist("quantities")
        
        if not p_ids:
            flash("Please add at least one item to the bill.", "warning")
            return redirect(url_for("billing.pos"))
            
        try:
            # 1. Calculate totals dynamically securely on backend
            subtotal = 0.0
            items_for_insert = []
            items_for_email = []
            
            # Mapping product ids to their current instances to avoid multiple DB calls
            prod_res = supabase.table("products").select("*").in_("id", p_ids).execute()
            products_dict = {str(p["id"]): p for p in prod_res.data}
            
            for pid, qty_str in zip(p_ids, p_qtys):
                qty = int(qty_str)
                if qty <= 0: continue
                
                prod = products_dict.get(str(pid))
                if not prod: continue
                
                price = float(prod["price"])
                total_price = price * qty
                subtotal += total_price
                
                items_for_insert.append({
                    "product_id": pid,
                    "quantity": qty,
                    "price_at_time": price
                })
                
                items_for_email.append({
                    "name": prod["name"],
                    "qty": qty,
                    "price": price,
                    "total": total_price
                })
                
                # Update stock
                new_stock = max(0, int(prod["stock"]) - qty)
                supabase.table("products").update({"stock": new_stock}).eq("id", pid).execute()

            if subtotal <= 0:
                flash("Invalid total amount.", "warning")
                return redirect(url_for("billing.pos"))

            tax_amount = subtotal * (gst_rate / 100.0)
            total_amount = subtotal + tax_amount
            
            # 2. Save Bill
            bill_data = {
                "customer_id": customer_id if customer_id else None,
                "subtotal": subtotal,
                "gst_rate": gst_rate,
                "tax_amount": tax_amount,
                "total_amount": total_amount
            }
            
            bill_res = supabase.table("bills").insert(bill_data).execute()
            bill_id = bill_res.data[0]["id"]
            bill_data["id"] = bill_id # for email
            
            # 3. Save Bill Items
            for item in items_for_insert:
                item["bill_id"] = bill_id
                supabase.table("bill_items").insert(item).execute()
            
            # 4. Email logic
            if send_email_flag and customer_id:
                cust_res = supabase.table("customers").select("email").eq("id", customer_id).execute()
                if cust_res.data and cust_res.data[0].get("email"):
                    send_invoice_email(cust_res.data[0]["email"], bill_data, items_for_email)
            
            flash(f"Bill #{bill_id} created successfully!", "success")
            return redirect(url_for("billing.print_bill", bill_id=bill_id))
            
        except Exception as e:
            flash(f"Failed to create bill: {str(e)}", "danger")
            return redirect(url_for("billing.pos"))
        
    try:
        res = supabase.table("products").select("*").order("name").execute()
        products = res.data
        cust_res = supabase.table("customers").select("*").order("name").execute()
        customers = cust_res.data
    except Exception as e:
        products = []
        customers = []
        flash("Failed to load data for billing.", "danger")
        
    return render_template("billing.html", products=products, customers=customers)

@billing_bp.route("/print/<int:bill_id>")
def print_bill(bill_id):
    if "user" not in session:
        return redirect(url_for("auth.login"))
        
    try:
        bill_res = supabase.table("bills").select("*, customers(*)").eq("id", bill_id).execute()
        if not bill_res.data:
            flash("Bill not found.", "danger")
            return redirect(url_for("billing.pos"))
            
        bill = bill_res.data[0]
        
        items_res = supabase.table("bill_items").select("*, products(name)").eq("bill_id", bill_id).execute()
        items = items_res.data
        
    except Exception as e:
        flash(f"Error retrieving bill: {str(e)}", "danger")
        return redirect(url_for("billing.pos"))
        
    return render_template("print_bill.html", bill=bill, items=items)

@billing_bp.route("/history")
def history():
    if "user" not in session:
        return redirect(url_for("auth.login"))
    try:
        res = supabase.table("bills").select("*, customers(*)").order("created_at", desc=True).execute()
        bills = res.data
    except Exception as e:
        flash(f"Error fetching bill history: {str(e)}", "danger")
        bills = []
        
    return render_template("bill_history.html", bills=bills)

@billing_bp.route("/resend_email/<int:bill_id>")
def resend_email(bill_id):
    if "user" not in session:
        return redirect(url_for("auth.login"))
        
    try:
        bill_res = supabase.table("bills").select("*, customers(*)").eq("id", bill_id).execute()
        if not bill_res.data or not bill_res.data[0].get("customers") or not bill_res.data[0]["customers"].get("email"):
            flash("Customer email not found for this bill.", "danger")
            return redirect(url_for("billing.history"))
            
        bill = bill_res.data[0]
        customer_email = bill["customers"]["email"]
        
        items_res = supabase.table("bill_items").select("*, products(name)").eq("bill_id", bill_id).execute()
        
        # Prepare item data for the email function
        items_for_email = []
        for item in items_res.data:
            items_for_email.append({
                "name": item.get("products", {}).get("name") if item.get("products") else "Unknown",
                "qty": item["quantity"],
                "price": item["price_at_time"],
                "total": float(item["price_at_time"]) * item["quantity"]
            })
            
        send_invoice_email(customer_email, bill, items_for_email)
        flash(f"Invoice email queued for {customer_email}!", "success")
        
    except Exception as e:
        flash(f"Failed to send email: {str(e)}", "danger")
        
    return redirect(url_for("billing.history"))
