import os
from flask import Flask, render_template, request, redirect, url_for, session
from dotenv import load_dotenv
import boto3
import uuid

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = "moviemagic_secret"

# -----------------------------
# Configuration
# -----------------------------
USE_MOCK_DB = False

AWS_REGION = os.getenv("us-east-1")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

USERS_TABLE_NAME = os.getenv(MovieMagic_Users)
BOOKINGS_TABLE_NAME = os.getenv(MovieMagic_Bookings)

# -----------------------------
# Initialize AWS
# -----------------------------
try:
    if not USE_MOCK_DB:
        dynamodb = boto3.resource(
            "dynamodb",
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY
        )

        users_table = dynamodb.Table(USERS_TABLE_NAME)
        bookings_table = dynamodb.Table(BOOKINGS_TABLE_NAME)

        print("✓ Using AWS DynamoDB")
    else:
        raise Exception("Mock mode enabled")

except Exception as e:
    print("⚠ AWS not available, using mock database")
    USE_MOCK_DB = True
    mock_users = {}
    mock_bookings = {}

# -----------------------------
# Routes
# -----------------------------
@app.route("/")
def index():
    return render_template("index.html")  # Get Started button → login

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        user_id = str(uuid.uuid4())

        if USE_MOCK_DB:
            mock_users[email] = {"user_id": user_id, "name": name, "email": email, "password": password}
        else:
            users_table.put_item(Item={"user_id": user_id, "name": name, "email": email, "password": password})

        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        if USE_MOCK_DB:
            user = mock_users.get(email)
        else:
            response = users_table.scan()
            user = None
            for u in response["Items"]:
                if u["email"] == email:
                    user = u
                    break

        if user and user["password"] == password:
            session["user"] = user["name"]
            return redirect(url_for("home1"))
        return "Invalid Login"

    return render_template("login.html")

@app.route("/home1")
def home1():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("home1.html", user=session["user"])

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact_us():
    return render_template("contact_us.html")

# Book Now page
@app.route("/b1", methods=["GET", "POST"])
def b1():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        movie = request.form["movie"]
        theater = request.form["theater"]
        address = request.form["address"]
        price = request.form["price"]
        seats = request.form["seats"]
        booking_id = str(uuid.uuid4())

        booking_data = {
            "booking_id": booking_id,
            "user": session["user"],
            "movie": movie,
            "theater": theater,
            "address": address,
            "price": price,
            "seats": seats
        }

        if USE_MOCK_DB:
            mock_bookings[booking_id] = booking_data
        else:
            bookings_table.put_item(Item=booking_data)

        return redirect(url_for("tickets", booking_id=booking_id))

    # GET request from Home1 "Book Now" button
    movie = request.args.get("movie")
    theater = request.args.get("theater")
    address = request.args.get("address")
    price = request.args.get("price")
    return render_template("b1.html", movie=movie, theater=theater, address=address, price=price)

# Ticket confirmation page
@app.route("/tickets")
def tickets():
    if "user" not in session:
        return redirect(url_for("login"))

    booking_id = request.args.get("booking_id")
    if not booking_id:
        return redirect(url_for("home1"))

    response = bookings_table.get_item(Key={"booking_id": booking_id})
    booking = response.get("Item")

    if not booking:
        return redirect(url_for("home1"))

    # Pass booking exactly as stored
    return render_template("tickets.html", booking=booking)
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))

# -----------------------------
# Run App
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
