"""Server setup is supplied. Add your routes inside create_app."""
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
import sqlite3
import secrets
from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from db_create import initialize_database, passwords

HERE = Path(__file__).resolve().parent


@contextmanager
def connect(request):
    """Use with connect(request) as db to save changes and close the connection."""
    connection = sqlite3.connect(request.app.state.database_path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def create_app(database_path="social.db"):
    # Initialization waits until the server or TestClient starts this app.
    # Importing this module does not open the normal database.
    @asynccontextmanager
    async def lifespan(app):
        initialize_database(app.state.database_path)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = Path(database_path).resolve()
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")

    @app.get("/health")
    def health():
        return {"status": "ready"}

    sessions = {}

    markdown = MarkdownIt("commonmark", {"html": False}).disable("image")
    templates.env.filters["markdown"] = markdown.render

    def current_user(request):
        return sessions.get(request.cookies.get("session"))

    def page(request, name, **context):
        context["user_id"] = current_user(request)
        return templates.TemplateResponse(
            request=request, name=name, context=context
        )

    @app.get("/")
    def home(request: Request, q: str = ""):
        with connect(request) as db:
            messages = db.execute("""
                SELECT messages.id, messages.message,
                       messages.created_at, users.username, users.age
                FROM messages
                JOIN users ON messages.sender_id = users.id
                WHERE messages.message LIKE ?
                ORDER BY messages.created_at DESC, messages.id DESC
            """, ["%" + q + "%"]).fetchall()

            replies = db.execute("""
                SELECT replies.message_id, replies.reply, users.username
                FROM replies
                JOIN users ON replies.sender_id = users.id
                ORDER BY replies.id
            """).fetchall()

        return page(request, "index.html",
                    messages=messages, replies=replies, q=q)

    @app.get("/create_user")
    def signup_form(request: Request):
        return page(request, "create_user.html")

    @app.post("/create_user")
    def signup(request: Request, username: str = Form(""),
               password: str = Form(""), confirm: str = Form("")):

        username = username.strip()

        if not username or not password:
            return page(request, "create_user.html",
                        error="Enter a username and password.")

        if password != confirm:
            return page(request, "create_user.html",
                        error="Passwords do not match.")

        try:
            with connect(request) as db:
                db.execute("""
                    INSERT INTO users (username, password)
                    VALUES (?, ?)
                """, [username, passwords.hash(password)])

        except sqlite3.IntegrityError:
            return page(request, "create_user.html",
                        error="Username already taken.")

        return RedirectResponse("/login", status_code=303)

    @app.get("/login")
    def login_form(request: Request):
        return page(request, "login.html")

    @app.post("/login")
    def login(request: Request, username: str = Form(""),
              password: str = Form("")):

        with connect(request) as db:
            user = db.execute("""
                SELECT id, password FROM users
                WHERE username = ?
            """, [username.strip()]).fetchone()

        if not user or not passwords.verify(password, user["password"]):
            return page(request, "login.html",
                        error="Incorrect username or password.")

        token = secrets.token_urlsafe(32)
        sessions[token] = user["id"]

        response = RedirectResponse("/", status_code=303)
        response.set_cookie("session", token, httponly=True)
        return response

    @app.get("/logout")
    def logout(request: Request):
        sessions.pop(request.cookies.get("session"), None)

        response = RedirectResponse("/", status_code=303)
        response.delete_cookie("session")
        return response

    @app.get("/create_message")
    def message_form(request: Request):
        if not current_user(request):
            return RedirectResponse("/login", status_code=303)

        return page(request, "create_message.html")

    @app.post("/create_message")
    def post_message(request: Request, message: str = Form("")):
        user_id = current_user(request)

        if not user_id:
            return RedirectResponse("/login", status_code=303)

        if not message.strip():
            return page(request, "create_message.html",
                        error="Enter a message.")

        with connect(request) as db:
            db.execute("""
                INSERT INTO messages (sender_id, message)
                VALUES (?, ?)
            """, [user_id, message])

        return RedirectResponse("/", status_code=303)

    @app.post("/reply/{message_id}")
    def reply(request: Request, message_id: int,
              reply: str = Form("")):

        user_id = current_user(request)

        if not user_id:
            return RedirectResponse("/login", status_code=303)

        with connect(request) as db:
            post = db.execute("""
                SELECT id FROM messages WHERE id = ?
            """, [message_id]).fetchone()

            if post and reply.strip():
                db.execute("""
                    INSERT INTO replies (message_id, sender_id, reply)
                    VALUES (?, ?, ?)
                """, [message_id, user_id, reply])

        return RedirectResponse("/", status_code=303)

    return app


app = create_app()