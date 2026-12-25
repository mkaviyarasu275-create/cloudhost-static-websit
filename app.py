from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.utils import secure_filename
from sqlalchemy import inspect, text
import csv
import io
import os
import uuid

app = Flask(__name__)

app.config["SECRET_KEY"] = "library-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///library.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

db = SQLAlchemy(app)

# ==============================
# IMAGE UPLOAD SETTINGS
# ==============================

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

UPLOAD_FOLDER = os.path.join(
    app.static_folder, "images", "book_covers"
)


def allowed_image(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==============================
# BOOK MODEL
# ==============================

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(50))
    quantity = db.Column(db.Integer, default=1)
    available = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    cover_image = db.Column(db.String(255), nullable=True)


# ==============================
# STUDENT MODEL
# ==============================

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    department = db.Column(db.String(100))


# ==============================
# ISSUE MODEL
# ==============================

class Issue(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    book_id = db.Column(
        db.Integer,
        db.ForeignKey("book.id"),
        nullable=False
    )

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("student.id"),
        nullable=False
    )

    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    return_date = db.Column(db.DateTime)
    status = db.Column(db.String(30), default="Issued")

    book = db.relationship("Book", backref="issues")
    student = db.relationship("Student", backref="issues")


# ==============================
# HOME
# ==============================

@app.route("/")
def index():
    return render_template("index.html")


# ==============================
# ADVANCED DASHBOARD
# ==============================

@app.route("/dashboard")
def dashboard():

    total_books = Book.query.count()
    total_students = Student.query.count()

    total_copies = db.session.query(
        db.func.coalesce(db.func.sum(Book.quantity), 0)
    ).scalar()

    available_books = db.session.query(
        db.func.coalesce(db.func.sum(Book.available), 0)
    ).scalar()

    issued_books = Issue.query.filter_by(
        status="Issued"
    ).count()

    returned_books = Issue.query.filter_by(
        status="Returned"
    ).count()

    category_rows = db.session.query(
        Book.category,
        db.func.count(Book.id)
    ).group_by(
        Book.category
    ).order_by(
        db.func.count(Book.id).desc()
    ).all()

    categories = []

    for category, count in category_rows:

        percentage = round(
            (count / total_books) * 100, 1
        ) if total_books else 0

        categories.append({
            "name": category or "Uncategorized",
            "count": count,
            "percentage": percentage
        })

    recent_issues = Issue.query.order_by(
        Issue.issue_date.desc()
    ).limit(8).all()

    recent_students = Student.query.order_by(
        Student.id.desc()
    ).limit(5).all()

    low_stock_books = Book.query.filter(
        Book.available <= 2
    ).order_by(
        Book.available.asc()
    ).limit(5).all()

    all_issues = Issue.query.all()

    monthly_issues = []

    current_month = datetime.now().replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    for i in range(5, -1, -1):

        year = current_month.year
        month = current_month.month - i

        while month <= 0:
            month += 12
            year -= 1

        count = sum(
            1 for issue in all_issues
            if issue.issue_date
            and issue.issue_date.year == year
            and issue.issue_date.month == month
        )

        monthly_issues.append({
            "month": datetime(year, month, 1).strftime("%b"),
            "count": count
        })

    max_monthly = max(
        [item["count"] for item in monthly_issues] + [1]
    )

    for item in monthly_issues:
        item["percentage"] = (
            item["count"] / max_monthly
        ) * 100

    return render_template(
        "dashboard.html",
        total_books=total_books,
        total_students=total_students,
        total_copies=total_copies,
        available_books=available_books,
        issued_books=issued_books,
        returned_books=returned_books,
        categories=categories,
        recent_issues=recent_issues,
        recent_students=recent_students,
        low_stock_books=low_stock_books,
        monthly_issues=monthly_issues
    )


# ==============================
# ADVANCED BOOK SEARCH
# ==============================

@app.route("/books")
def books():

    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    availability = request.args.get("availability", "").strip()
    sort = request.args.get("sort", "newest").strip()

    book_query = Book.query

    if search:
        search_term = f"%{search}%"

        book_query = book_query.filter(
            db.or_(
                Book.title.ilike(search_term),
                Book.author.ilike(search_term),
                Book.isbn.ilike(search_term),
                Book.category.ilike(search_term)
            )
        )

    if category:
        book_query = book_query.filter(
            Book.category == category
        )

    if availability == "available":
        book_query = book_query.filter(Book.available > 0)

    elif availability == "unavailable":
        book_query = book_query.filter(Book.available <= 0)

    if sort == "title":
        book_query = book_query.order_by(Book.title.asc())

    elif sort == "author":
        book_query = book_query.order_by(Book.author.asc())

    elif sort == "oldest":
        book_query = book_query.order_by(Book.id.asc())

    else:
        book_query = book_query.order_by(Book.id.desc())

    total_results = book_query.count()

    pagination = book_query.paginate(
        page=page,
        per_page=20,
        error_out=False
    )

    categories = [
        row[0] for row in
        db.session.query(Book.category)
        .filter(Book.category.isnot(None))
        .distinct()
        .order_by(Book.category.asc())
        .all()
    ]

    return render_template(
        "books.html",
        books=pagination.items,
        pagination=pagination,
        search=search,
        category=category,
        availability=availability,
        sort=sort,
        categories=categories,
        total_results=total_results,
        current_filter=availability
    )


# ==============================
# ADD BOOK
# ==============================

@app.route("/add-book", methods=["GET", "POST"])
def add_book():

    if request.method == "POST":

        try:
            quantity = int(request.form["quantity"])

            if quantity < 0:
                flash("Quantity cannot be negative.", "error")
                return redirect(url_for("add_book"))

        except (ValueError, KeyError):
            flash("Please enter a valid quantity.", "error")
            return redirect(url_for("add_book"))

        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        isbn = request.form.get("isbn", "").strip()

        if not title or not author or not category:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("add_book"))

        cover_file = request.files.get("cover_image")
        cover_filename = None

        if cover_file and cover_file.filename:

            safe_name = secure_filename(cover_file.filename)

            if not safe_name or not allowed_image(safe_name):
                flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "error")
                return redirect(url_for("add_book"))

            extension = safe_name.rsplit(".", 1)[1].lower()
            cover_filename = f"{uuid.uuid4().hex}.{extension}"

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)

            cover_path = os.path.join(UPLOAD_FOLDER, cover_filename)
            cover_file.save(cover_path)

        book = Book(
            title=title,
            author=author,
            category=category,
            isbn=isbn,
            quantity=quantity,
            available=quantity,
            cover_image=cover_filename
        )

        try:
            db.session.add(book)
            db.session.commit()

        except Exception:
            db.session.rollback()

            if cover_filename:
                cover_path = os.path.join(UPLOAD_FOLDER, cover_filename)

                if os.path.exists(cover_path):
                    os.remove(cover_path)

            flash("Unable to save book. Please try again.", "error")
            return redirect(url_for("add_book"))

        flash("Book added successfully!", "success")
        return redirect(url_for("books"))

    return render_template("add_book.html")


# ==============================
# EDIT BOOK
# ==============================

@app.route("/edit-book/<int:book_id>", methods=["GET", "POST"])
def edit_book(book_id):

    book = db.get_or_404(Book, book_id)

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        isbn = request.form.get("isbn", "").strip()

        try:
            quantity = int(request.form.get("quantity", ""))

        except (ValueError, TypeError):
            flash("Please enter a valid quantity.", "error")
            return redirect(url_for("edit_book", book_id=book.id))

        if not title or not author or not category:
            flash("Please fill all required fields.", "error")
            return redirect(url_for("edit_book", book_id=book.id))

        issued_count = book.quantity - book.available

        if quantity < 0 or quantity < issued_count:
            flash(
                f"Quantity cannot be less than {issued_count} because those copies are currently issued.",
                "error"
            )
            return redirect(url_for("edit_book", book_id=book.id))

        new_image = request.files.get("cover_image")
        saved_filename = None

        if new_image and new_image.filename:

            safe_name = secure_filename(new_image.filename)

            if not safe_name or not allowed_image(safe_name):
                flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "error")
                return redirect(url_for("edit_book", book_id=book.id))

            extension = safe_name.rsplit(".", 1)[1].lower()
            saved_filename = f"{uuid.uuid4().hex}.{extension}"

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)

            new_image_path = os.path.join(UPLOAD_FOLDER, saved_filename)
            new_image.save(new_image_path)

        old_image = book.cover_image

        try:
            book.title = title
            book.author = author
            book.category = category
            book.isbn = isbn
            book.quantity = quantity
            book.available = quantity - issued_count

            if saved_filename:
                book.cover_image = saved_filename

            db.session.commit()

            if saved_filename and old_image:
                old_image_path = os.path.join(UPLOAD_FOLDER, old_image)

                if os.path.isfile(old_image_path):
                    os.remove(old_image_path)

            flash("Book details updated successfully!", "success")
            return redirect(url_for("book_details", book_id=book.id))

        except Exception:
            db.session.rollback()

            if saved_filename:
                new_image_path = os.path.join(UPLOAD_FOLDER, saved_filename)

                if os.path.isfile(new_image_path):
                    os.remove(new_image_path)

            flash("Unable to update book. Please try again.", "error")
            return redirect(url_for("edit_book", book_id=book.id))

    return render_template("edit_book.html", book=book)


# ==============================
# CSV BULK IMPORT
# ==============================

@app.route("/import-books", methods=["GET", "POST"])
def import_books():

    if request.method == "POST":

        file = request.files.get("file")

        if not file or file.filename == "":
            flash("Please select a CSV file.", "error")
            return redirect(url_for("import_books"))

        if not file.filename.lower().endswith(".csv"):
            flash("Only CSV files are allowed.", "error")
            return redirect(url_for("import_books"))

        try:
            content = file.stream.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(content))

            required_columns = {
                "title", "author", "category", "isbn", "quantity"
            }

            if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
                flash("CSV columns are incorrect.", "error")
                return redirect(url_for("import_books"))

            imported = 0
            skipped = 0

            seen_isbns = {
                isbn for (isbn,) in db.session.query(Book.isbn).all()
                if isbn
            }

            for row in reader:

                try:
                    title = (row.get("title") or "").strip()
                    author = (row.get("author") or "").strip()
                    category = (row.get("category") or "").strip()
                    isbn = (row.get("isbn") or "").strip()
                    quantity = int(row.get("quantity") or 0)

                    if not title or not author or not category or quantity < 0:
                        skipped += 1
                        continue

                    if isbn and isbn in seen_isbns:
                        skipped += 1
                        continue

                    book = Book(
                        title=title,
                        author=author,
                        category=category,
                        isbn=isbn,
                        quantity=quantity,
                        available=quantity
                    )

                    db.session.add(book)

                    if isbn:
                        seen_isbns.add(isbn)

                    imported += 1

                except (ValueError, TypeError):
                    skipped += 1

            db.session.commit()

            flash(
                f"Imported: {imported} books | Skipped: {skipped}",
                "success"
            )

        except (UnicodeDecodeError, csv.Error):
            db.session.rollback()
            flash("Invalid CSV file.", "error")

        return redirect(url_for("books"))

    return render_template("import_books.html")


# ==============================
# BOOK DETAILS
# ==============================

@app.route("/book/<int:book_id>")
def book_details(book_id):

    book = db.get_or_404(Book, book_id)

    return render_template("book_details.html", book=book)


# ==============================
# STUDENTS
# ==============================

@app.route("/students")
def students():

    all_students = Student.query.order_by(
        Student.id.desc()
    ).all()

    return render_template("students.html", students=all_students)


# ==============================
# ADD STUDENT
# ==============================

@app.route("/add-student", methods=["POST"])
def add_student():

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    department = request.form.get("department", "").strip()

    if not name or not email or not department:
        flash("Please fill in all student details.", "error")
        return redirect(url_for("students"))

    existing_student = Student.query.filter_by(email=email).first()

    if existing_student:
        flash("This email is already registered.", "error")
        return redirect(url_for("students"))

    student = Student(
        name=name,
        email=email,
        department=department
    )

    db.session.add(student)
    db.session.commit()

    flash("Student added successfully!", "success")
    return redirect(url_for("students"))


# ==============================
# ISSUE BOOK
# ==============================

@app.route("/issue-book", methods=["GET", "POST"])
def issue_book():

    if request.method == "POST":

        try:
            book_id = int(request.form["book_id"])
            student_id = int(request.form["student_id"])

        except (ValueError, KeyError):
            flash("Please select a valid book and student.", "error")
            return redirect(url_for("issue_book"))

        book = db.session.get(Book, book_id)
        student = db.session.get(Student, student_id)

        if not book or not student:
            flash("Book or student not found.", "error")
            return redirect(url_for("issue_book"))

        if book.available <= 0:
            flash("Book is not available!", "error")
            return redirect(url_for("issue_book"))

        issue = Issue(
            book_id=book.id,
            student_id=student.id
        )

        book.available -= 1

        db.session.add(issue)
        db.session.commit()

        flash("Book issued successfully!", "success")
        return redirect(url_for("dashboard"))

    all_books = Book.query.filter(Book.available > 0).all()
    all_students = Student.query.all()

    return render_template(
        "issue_book.html",
        books=all_books,
        students=all_students
    )


# ==============================
# RETURN BOOK
# ==============================

@app.route("/return-book/<int:issue_id>", methods=["POST"])
def return_book(issue_id):

    issue = db.get_or_404(Issue, issue_id)

    if issue.status == "Issued":

        issue.status = "Returned"
        issue.return_date = datetime.utcnow()
        issue.book.available += 1

        db.session.commit()

        flash("Book returned successfully!", "success")

    else:
        flash("This book has already been returned.", "error")

    return redirect(url_for("history"))


# ==============================
# HISTORY
# ==============================

@app.route("/history")
def history():

    issue_query = Issue.query
    status = request.args.get("status")

    if status in ["Issued", "Returned"]:
        issue_query = issue_query.filter_by(status=status)

    issues = issue_query.order_by(Issue.id.desc()).all()

    return render_template("history.html", issues=issues)


# ==============================
# PROFESSIONAL REPORT ANALYSIS
# ==============================

@app.route("/reports")
def reports():

    # Basic statistics

    total_books = Book.query.count()
    total_students = Student.query.count()

    total_copies = db.session.query(
        db.func.coalesce(db.func.sum(Book.quantity), 0)
    ).scalar()

    available_books = db.session.query(
        db.func.coalesce(db.func.sum(Book.available), 0)
    ).scalar()

    issued_books = Issue.query.filter_by(
        status="Issued"
    ).count()

    returned_books = Issue.query.filter_by(
        status="Returned"
    ).count()

    # Category analysis

    category_rows = db.session.query(
        Book.category,
        db.func.count(Book.id)
    ).group_by(
        Book.category
    ).order_by(
        db.func.count(Book.id).desc()
    ).all()

    categories = []

    for category, count in category_rows:

        percentage = round(
            (count / total_books) * 100, 1
        ) if total_books else 0

        categories.append({
            "name": category or "Uncategorized",
            "count": count,
            "percentage": percentage
        })

    # Monthly issue analysis

    all_issues = Issue.query.all()
    monthly_issues = []

    current_month = datetime.now().replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    for i in range(5, -1, -1):

        year = current_month.year
        month = current_month.month - i

        while month <= 0:
            month += 12
            year -= 1

        count = sum(
            1 for issue in all_issues
            if issue.issue_date
            and issue.issue_date.year == year
            and issue.issue_date.month == month
        )

        monthly_issues.append({
            "month": datetime(year, month, 1).strftime("%b"),
            "count": count
        })

    # Low stock books

    low_stock_books = Book.query.filter(
        Book.available <= 2
    ).order_by(
        Book.available.asc()
    ).limit(5).all()

    # Recent activities

    recent_issues = Issue.query.order_by(
        Issue.issue_date.desc()
    ).limit(8).all()

    return render_template(
        "reports.html",
        total_books=total_books,
        total_students=total_students,
        total_copies=total_copies,
        available_books=available_books,
        issued_books=issued_books,
        returned_books=returned_books,
        categories=categories,
        monthly_issues=monthly_issues,
        low_stock_books=low_stock_books,
        recent_issues=recent_issues
    )


# ==============================
# DELETE BOOK
# ==============================

@app.route("/delete-book/<int:book_id>", methods=["POST"])
def delete_book(book_id):

    book = db.get_or_404(Book, book_id)

    issued_count = book.quantity - book.available

    if issued_count > 0:
        flash(
            "Cannot delete this book because some copies are currently issued.",
            "error"
        )
        return redirect(url_for("book_details", book_id=book.id))

    try:
        old_image = book.cover_image

        Issue.query.filter_by(book_id=book.id).delete(
            synchronize_session=False
        )

        db.session.delete(book)
        db.session.commit()

        if old_image:
            old_path = os.path.join(UPLOAD_FOLDER, old_image)

            if os.path.isfile(old_path):
                os.remove(old_path)

        flash("Book deleted successfully!", "success")

    except Exception:
        db.session.rollback()
        flash("Unable to delete book. Please try again.", "error")

    return redirect(url_for("books"))


# ==============================
# DATABASE + SAFE MIGRATION
# ==============================

with app.app_context():

    db.create_all()

    columns = {
        column["name"]
        for column in inspect(db.engine).get_columns("book")
    }

    if "cover_image" not in columns:
        db.session.execute(
            text("ALTER TABLE book ADD COLUMN cover_image VARCHAR(255)")
        )
        db.session.commit()

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ==============================
# RUN SERVER
# ==============================

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5001
    )