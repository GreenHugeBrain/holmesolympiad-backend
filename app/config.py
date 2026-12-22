import os
import tempfile
from datetime import timedelta


def _db_url():
    url = os.getenv("DATABASE_URL", "sqlite:///holmes.db")
    return url.replace("postgres://", "postgresql://", 1) if url.startswith("postgres://") else url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-not-for-production-use-0000")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "60")))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    SQLALCHEMY_DATABASE_URI = _db_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", "instance/uploads")
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    REGISTRATION_FEE_MINOR = int(os.getenv("REGISTRATION_FEE_MINOR", "1000"))
    CURRENCY = "GEL"
    CODE_PREFIX = "HO-"
    PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "mock")
    PAYMENT_WEBHOOK_SECRET = os.getenv("PAYMENT_WEBHOOK_SECRET", "change-me")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    BEHIND_PROXY = os.getenv("BEHIND_PROXY", "0") == "1"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    RATELIMIT_ENABLED = False
    UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "holmes-test-uploads")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


class ProductionConfig(Config):
    @staticmethod
    def init_app(app):
        weak = [k for k in ("SECRET_KEY", "JWT_SECRET_KEY", "PAYMENT_WEBHOOK_SECRET")
                if app.config[k].startswith(("dev-secret", "change-me"))]
        if weak:
            raise RuntimeError(f"Set strong values for: {', '.join(weak)}")
        # Temporary opt-in until a real bank gateway is integrated: ALLOW_MOCK_PAYMENTS=1
        # lets anyone "pay" without money, so remove it as soon as a real provider exists.
        if app.config["PAYMENT_PROVIDER"] == "mock" and os.getenv("ALLOW_MOCK_PAYMENTS") != "1":
            raise RuntimeError("PAYMENT_PROVIDER=mock is not allowed in production "
                               "(set ALLOW_MOCK_PAYMENTS=1 to override temporarily)")


CONFIG = {"development": DevelopmentConfig, "testing": TestingConfig, "production": ProductionConfig}
