"""
Models SQLAlchemy para o sistema GB Chamada.
"""

from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Student(db.Model):
    """Modelo de Aluno."""

    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    belt = db.Column(db.String(50), nullable=False, default="Branca")
    stripes = db.Column(db.Integer, default=0)
    dob = db.Column(db.Date, nullable=True)
    last_stripe_date = db.Column(db.Date, nullable=True)
    last_belt_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    attendances = db.relationship("Attendance", back_populates="student", cascade="all, delete-orphan")

    def to_dict(self):
        """Retorna o aluno como dict para JSON."""
        return {
            "id": self.id,
            "name": self.name,
            "belt": self.belt,
            "stripes": self.stripes,
            "dob": self.dob.isoformat() if self.dob else "1990-01-01",
            "lastStripeDate": self.last_stripe_date.isoformat() if self.last_stripe_date else "2025-01-01",
            "lastBeltDate": self.last_belt_date.isoformat() if self.last_belt_date else "2025-01-01",
        }


class Attendance(db.Model):
    """Modelo de Presença/Check-in."""

    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    checkin = db.Column(db.Boolean, default=False)  # Check-in manual
    confirmed = db.Column(db.Boolean, default=False)  # Confirmado por IA
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship("Student", back_populates="attendances")

    __table_args__ = (
        db.UniqueConstraint("student_id", "date", name="unique_student_date"),
    )

    def to_dict(self):
        """Retorna a presença como dict."""
        return {
            "id": self.id,
            "student_id": self.student_id,
            "date": self.date.isoformat(),
            "checkin": self.checkin,
            "confirmed": self.confirmed,
        }
