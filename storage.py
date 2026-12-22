from pathlib import Path

UPLOADS = Path(__file__).parent / "uploads"


def pdf_path(lesson_id):
    return UPLOADS / f"{lesson_id}.pdf"


def save_pdf(lesson_id, data):
    UPLOADS.mkdir(exist_ok=True)
    pdf_path(lesson_id).write_bytes(data)


def read_pdf(lesson_id):
    return pdf_path(lesson_id).read_bytes()


def delete_pdf(lesson_id):
    pdf_path(lesson_id).unlink(missing_ok=True)