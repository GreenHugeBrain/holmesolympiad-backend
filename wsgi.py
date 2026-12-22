from dotenv import load_dotenv

load_dotenv()  # read .env when started by waitress/gunicorn (the flask CLI does it itself)

from app import create_app  # noqa: E402

app = create_app()
