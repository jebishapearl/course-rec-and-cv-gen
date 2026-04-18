from flask import Flask
from database import init_db
from routes.pages import pages_bp
from routes.search import search_bp
from routes.wishlist import wishlist_bp
from routes.resumes import resumes_bp

app = Flask(__name__)

init_db()

app.register_blueprint(pages_bp)
app.register_blueprint(search_bp)
app.register_blueprint(wishlist_bp)
app.register_blueprint(resumes_bp)

if __name__ == "__main__":
    app.run(debug=True)