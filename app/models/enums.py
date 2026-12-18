import enum


class Role(str, enum.Enum):
    student = "student"
    driver = "driver"
    admin = "admin"


class FeedbackKind(str, enum.Enum):
    rating = "rating"
    complaint = "complaint"
