from flask import Flask, render_template, jsonify, request
import datetime

app = Flask(__name__)

# ============================================================
# "Database" internal sementara (in-memory)
# ============================================================
account_data = {
    "username": "User",
    "balance_val": 25000,
    "income_percentage": 60,
    "outcome_percentage": 40,
    "pin": "1234"  # PIN keamanan default untuk membuka celengan
}

# Data riwayat transaksi dummy
transactions_db = [
    {"date": "2026-06-07 14:30", "type": "income", "amount": 10000, "note": "Uang jajan sisa"},
    {"date": "2026-06-07 11:15", "type": "outcome", "amount": 15000, "note": "Beli kopi boba"},
    {"date": "2026-06-06 09:00", "type": "income", "amount": 30000, "note": "Setoran celengan harian"},
    {"date": "2026-06-05 18:45", "type": "outcome", "amount": 5000, "note": "Bayar parkir"},
]


# ============================================================
# ROUTES - Halaman (Pages)
# ============================================================
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/transaction-history')
def transaction_history():
    return render_template('transaction-history.html')


# ============================================================
# ROUTES - API
# ============================================================
@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    formatted_data = {
        "username": account_data["username"],
        "balance": f"Rp {account_data['balance_val']:,}".replace(",", "."),
        "income": account_data["income_percentage"],
        "outcome": account_data["outcome_percentage"]
    }
    return jsonify(formatted_data)


@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    # Format data nominal menjadi Rupiah sebelum dikirim ke frontend
    formatted_list = []
    for t in transactions_db:
        prefix = "+" if t["type"] == "income" else "-"
        formatted_list.append({
            "date": t["date"],
            "type": t["type"],
            "note": t["note"],
            "amount": f"{prefix} Rp {t['amount']:,}".replace(",", ".")
        })
    return jsonify(formatted_list)


@app.route('/api/transaction', methods=['POST'])
def add_transaction():
    data = request.get_json()
    if not data or 'type' not in data or 'amount' not in data:
        return jsonify({"status": "failed", "message": "Invalid parameter"}), 400

    amount = data['amount']
    note = data.get('note', 'Input Hardware')

    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    # Simpan ke list transaksi teratas
    transactions_db.insert(0, {
        "date": current_time,
        "type": data['type'],
        "amount": amount,
        "note": note
    })

    if data['type'] == 'income':
        account_data['balance_val'] += amount
        account_data['income_percentage'] = min(account_data['income_percentage'] + 5, 100)
    elif data['type'] == 'outcome':
        account_data['balance_val'] -= amount
        account_data['outcome_percentage'] = min(account_data['outcome_percentage'] + 5, 100)

    return jsonify({"status": "success", "new_balance": account_data['balance_val']})


@app.route('/api/verify-pin', methods=['POST'])
def verify_pin():
    """
    Endpoint untuk validasi PIN saat tombol "Buka Celengan" ditekan.
    Nantinya endpoint ini juga bisa meneruskan sinyal "buka kunci"
    ke perangkat ESP32 (misal melalui MQTT/HTTP request ke device).
    """
    data = request.get_json()

    if not data or 'pin' not in data:
        return jsonify({"status": "failed", "message": "PIN tidak boleh kosong"}), 400

    pin_input = str(data['pin'])

    if pin_input == account_data['pin']:
        # TODO: kirim sinyal "unlock" ke ESP32 di sini
        return jsonify({"status": "success", "message": "PIN benar, celengan terbuka!"})
    else:
        return jsonify({"status": "failed", "message": "PIN salah, coba lagi."}), 401


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
