from flask import Flask, render_template, request, jsonify
import psycopg2
import os
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DB_NAME = os.getenv("DB_NAME", "reservas_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres") 
DB_HOST = os.getenv("DB_HOST", "localhost")

def get_db_connection():
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST
    )
    return conn

def setup_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reservas (
            cadeira TEXT PRIMARY KEY,
            nome TEXT NOT NULL,
            email TEXT NOT NULL,
            data_reserva DATE NOT NULL DEFAULT CURRENT_DATE
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/reservas", methods=["GET"])
def get_reservas():
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT * FROM reservas;")
    reservas = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(reservas)

@app.route("/api/reservar", methods=["POST"])
def reservar():
    data = request.get_json()
    cadeira = data.get("cadeira")
    nome = data.get("nome")
    email = data.get("email")

    if not all([cadeira, nome, email]):
        return jsonify({"status": "error", "message": "Todos os campos são obrigatórios."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO reservas (cadeira, nome, email) VALUES (%s, %s, %s);",
            (cadeira, nome, email)
        )
        conn.commit()
        new_reserva = {"cadeira": cadeira, "nome": nome, "email": email}
        return jsonify({"status": "success", "message": "Reserva criada!", "reserva": new_reserva}), 201
    
    except psycopg2.IntegrityError: 
        conn.rollback()
        return jsonify({"status": "error", "message": "Esta cadeira já está reservada."}), 409
    finally:
        cursor.close()
        conn.close()


@app.route("/api/reservas/<string:cadeira_id>", methods=["DELETE"])
def deletar(cadeira_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM reservas WHERE cadeira = %s;", (cadeira_id,))
    deleted_rows = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()

    if deleted_rows > 0:
        return jsonify({"status": "success", "message": "Reserva cancelada com sucesso."}), 200
    else:
        return jsonify({"status": "error", "message": "Reserva não encontrada."}), 404


if __name__ == "__main__":
    setup_database() 
    app.run(debug=True)