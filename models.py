"""
models.py — SQLAlchemy models: User (auth) + History (nhận diện)
"""
from datetime import datetime, timedelta
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


# ─────────────────────────────────────────
# MODEL: User
# ─────────────────────────────────────────
class User(db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20),  default="user")   # "user" | "admin"
    created_at    = db.Column(db.DateTime,    default=datetime.now)
    is_active     = db.Column(db.Boolean,     default=True)

    # relationship: lịch sử nhận diện thuộc về user này
    histories = db.relationship("History", backref="user", lazy=True)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self):
        return {
            "id":         self.id,
            "username":   self.username,
            "role":       self.role,
            "created_at": self.created_at.strftime("%d/%m/%Y %H:%M"),
            "is_active":  self.is_active,
        }


# ─────────────────────────────────────────
# MODEL: History  (thêm user_id FK)
# ─────────────────────────────────────────
class History(db.Model):
    __tablename__ = "history"

    id               = db.Column(db.Integer,     primary_key=True, autoincrement=True)
    user_id          = db.Column(db.Integer,     db.ForeignKey("users.id"), nullable=True)
    timestamp        = db.Column(db.DateTime,    default=datetime.now, nullable=False)
    image_filename   = db.Column(db.String(255), nullable=False)
    disease_name     = db.Column(db.String(255), nullable=False)
    confidence       = db.Column(db.Float,       nullable=False)
    top1_name        = db.Column(db.String(255))
    top2_name        = db.Column(db.String(255))
    top2_confidence  = db.Column(db.Float)
    top3_name        = db.Column(db.String(255))
    top3_confidence  = db.Column(db.Float)
    source           = db.Column(db.String(20),  default="Upload")

    def to_dict(self):
        return {
            "id":              self.id,
            "timestamp":       self.timestamp.strftime("%H:%M:%S %d/%m/%Y"),
            "timestamp_raw":   self.timestamp.isoformat(),
            "image_filename":  self.image_filename,
            "disease_name":    self.disease_name,
            "confidence":      f"{self.confidence:.2f}%",
            "top2_name":       self.top2_name,
            "top2_confidence": f"{self.top2_confidence:.2f}%" if self.top2_confidence else "",
            "source":          self.source,
            "username":        self.user.username if self.user else "—",
        }


# ─────────────────────────────────────────
# HELPER: lưu lịch sử (dùng ở app.py)
# ─────────────────────────────────────────
def save_history_record(image_filename, disease_name, confidence,
                        top3_list, source="Upload", user_id=None):
    cutoff    = datetime.now() - timedelta(seconds=30)
    duplicate = History.query.filter(
        History.disease_name == disease_name,
        History.timestamp    >= cutoff,
        History.user_id      == user_id,
    ).first()
    if duplicate:
        return duplicate

    top2 = top3_list[1] if len(top3_list) > 1 else None
    top3 = top3_list[2] if len(top3_list) > 2 else None

    record = History(
        user_id         = user_id,
        image_filename  = image_filename,
        disease_name    = disease_name,
        confidence      = float(str(confidence).replace("%", "")),
        top1_name       = top3_list[0]["class"] if top3_list else None,
        top2_name       = top2["class"]          if top2 else None,
        top2_confidence = float(str(top2["confidence"]).replace("%", "")) if top2 else None,
        top3_name       = top3["class"]           if top3 else None,
        top3_confidence = float(str(top3["confidence"]).replace("%", "")) if top3 else None,
        source          = source,
    )
    db.session.add(record)
    db.session.commit()
    return record
