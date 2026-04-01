from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

def calculate_risk(amount, customer_type, payment_terms, days_sent, late_payments, industry):
    score = 0

    if amount > 100000:
        score += 75 * 0.20
    elif amount > 50000:
        score += 55 * 0.20
    elif amount > 20000:
        score += 40 * 0.20
    elif amount > 5000:
        score += 25 * 0.20
    else:
        score += 15 * 0.20

    cust_map = {"enterprise": 20, "mid_market": 35, "smb": 60, "new": 80}
    score += cust_map.get(customer_type, 50) * 0.25

    terms_map = {"net15": 20, "net30": 35, "net45": 50, "net60": 65, "net90": 85}
    score += terms_map.get(payment_terms, 50) * 0.15

    behavior_score = min(100, late_payments * 25)
    score += behavior_score * 0.30

    due_map = {"net15": 15, "net30": 30, "net45": 45, "net60": 60, "net90": 90}
    due_days = due_map.get(payment_terms, 30)
    overdue = days_sent - due_days
    if overdue <= 0:
        aging_score = min(40, (days_sent / max(due_days, 1)) * 40)
    elif overdue <= 15:
        aging_score = 55
    elif overdue <= 30:
        aging_score = 75
    else:
        aging_score = 95
    score += aging_score * 0.10

    total = round(score)

    if total >= 65:
        level = "HIGH"
        recommendation = "Escalate immediately. Consider requiring upfront payment or credit hold."
        on_time_prob = "28%"
    elif total >= 35:
        level = "MEDIUM"
        recommendation = "Send payment reminder. Monitor closely over next 7 days."
        on_time_prob = "61%"
    else:
        level = "LOW"
        recommendation = "Standard follow-up. Payment likely on time."
        on_time_prob = "87%"

    return {
        "risk_level": level,
        "risk_score": total,
        "on_time_probability": on_time_prob,
        "overdue_days": int(max(0, overdue)),
        "recommendation": recommendation,
        "breakdown": {
            "amount_score": round(min(100, amount / 1000)),
            "customer_score": cust_map.get(customer_type, 50),
            "terms_score": terms_map.get(payment_terms, 50),
            "behavior_score": int(behavior_score),
            "aging_score": int(aging_score)
        }
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "OK"})

@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json()
        amount = float(data.get("amount", 0))
        customer_type = data.get("customer_type", "smb")
        payment_terms = data.get("payment_terms", "net30")
        days_sent = int(data.get("days_sent", 0))
        late_payments = int(data.get("late_payments", 0))
        industry = data.get("industry", "tech")
        if amount <= 0:
            return jsonify({"error": "Amount must be greater than 0"}), 400
        result = calculate_risk(amount, customer_type, payment_terms, days_sent, late_payments, industry)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
