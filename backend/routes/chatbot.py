import os
from flask import Blueprint, request, jsonify, session
from backend.supabase_client import supabase
from openai import OpenAI
from datetime import datetime

chatbot_bp = Blueprint("chatbot", __name__, url_prefix="/api/chatbot")

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY")

@chatbot_bp.route("/ask", methods=["POST"])
def ask():
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    user_query = request.json.get("query", "").lower()
    
    if not NVIDIA_API_KEY:
        return jsonify({"response": "NVIDIA_API_KEY is not configured."})
        
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=NVIDIA_API_KEY
    )
    
    # 1. Use simple safe predefined intents
    intent_prompt = f"""
    Classify the following query into one of these EXACT categories. Respond with only the category word:
    - TODAY_SALES (if asking about sales, revenue, or bills today)
    - TOTAL_PRODUCTS (if asking about the total count of products in inventory)
    - LOW_STOCK (if asking about low stock items, things running out, etc.)
    - OTHER (if it's none of the above)
    
    User Query: "{user_query}"
    """
    
    try:
        completion = client.chat.completions.create(
            model="meta/llama-3.1-8b-instruct",
            messages=[{"role": "user", "content": intent_prompt}],
            temperature=0.1,
            max_tokens=10,
        )
        intent = completion.choices[0].message.content.strip().upper()
    except Exception as e:
        return jsonify({"response": "I'm sorry, I couldn't process your request right now."})

    # 2. Execute safe predefined queries based on intent
    response_data = ""
    try:
        if "TODAY_SALES" in intent:
            # For simplicity in this project, just calculate total sales overall or we can try to filter by today
            # Let's just fetch all bills and calculate today's sum in python
            res = supabase.table("bills").select("total_amount, created_at").execute()
            today = datetime.now().date()
            today_sales = 0
            for row in res.data:
                # Format: "2024-04-09T10:00:00+00:00"
                created_date = datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")).date()
                if created_date == today:
                    today_sales += row["total_amount"]
            response_data = f"Today's total sales match Rs. {today_sales}."
            
        elif "TOTAL_PRODUCTS" in intent:
            res = supabase.table("products").select("id", count="exact").execute()
            count = res.count if res.count is not None else 0
            response_data = f"There are a total of {count} products in the inventory."
            
        elif "LOW_STOCK" in intent:
            # Low stock threshold is 10
            res = supabase.table("products").select("name, stock").lt("stock", 10).execute()
            if not res.data:
                response_data = "Great news! No products are low on stock."
            else:
                items_str = ", ".join([f"{item['name']} ({item['stock']} left)" for item in res.data])
                response_data = f"The following items are low on stock: {items_str}."
                
        else:
            response_data = "I'm a simple AI for this project. I can only answer about today's sales, total products, and low stock items."
            
    except Exception as e:
        response_data = "An error occurred while fetching information from the database."
        
    return jsonify({"response": response_data})
