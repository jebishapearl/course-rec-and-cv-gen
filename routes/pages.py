from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)

@pages_bp.route("/")
def ui():
    return render_template("index.html")

@pages_bp.route("/wishlist-page")
def wishlist_page():
    return render_template("wishlist.html")

@pages_bp.route("/my-resumes")
def my_resumes_page():
    return render_template("my_resumes.html")

@pages_bp.route("/resume-builder")
def resume_builder_page():
    return render_template("resume.html")