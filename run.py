import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug mode is off unless asked for, because it lets visitors run code on the server
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
