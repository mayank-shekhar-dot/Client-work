from flask import Blueprint, render_template

blogs = Blueprint("blogs", __name__, url_prefix="/blogs")

@blogs.route("/", methods=["GET"])
def blogs_page():
    return render_template("blogs.html")