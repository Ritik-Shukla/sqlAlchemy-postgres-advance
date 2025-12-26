from fastapi import FastAPI, Depends, HTTPException
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
import os

app = FastAPI()
Base = declarative_base()

# 1. Key Vault se connection string lena
KEY_VAULT_URL = os.getenv("KEY_VAULT_URL")
SECRET_NAME = "SqlConnectionString"
credential = DefaultAzureCredential()
secret_client = SecretClient(vault_url=KEY_VAULT_URL, credential=credential)
connection_string = secret_client.get_secret(SECRET_NAME).value

# 2. SQLAlchemy Engine (connection pool)
engine = create_engine(
    f"mssql+pyodbc:///?odbc_connect={connection_string}",
    pool_size=5,
    max_overflow=2,
    pool_timeout=30,
    pool_recycle=1800
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

# 3. ORM Model (Student Table)
class Student(Base):
    __tablename__ = "Students"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    course = Column(String, nullable=False)
    marks = Column(Float, nullable=False)

# Table create kar do agar nahi hai
Base.metadata.create_all(bind=engine)

# 4. Dependency: DB session generator
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -----------------------
# CRUD Endpoints
# -----------------------

# Create Student
@app.post("/students")
def create_student(name: str, course: str, marks: float, db: Session = Depends(get_db)):
    new_student = Student(name=name, course=course, marks=marks)
    db.add(new_student)
    db.commit()
    db.refresh(new_student)
    return {"message": "Student created successfully", "id": new_student.id}

# Read All Students
@app.get("/students")
def get_students(db: Session = Depends(get_db)):
    return db.query(Student).all()

# Read One Student
@app.get("/students/{student_id}")
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student

# Update Student
@app.put("/students/{student_id}")
def update_student(student_id: int, name: str, course: str, marks: float, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    student.name = name
    student.course = course
    student.marks = marks
    db.commit()
    db.refresh(student)
    return {"message": "Student updated successfully"}

# Delete Student
@app.delete("/students/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(student)
    db.commit()
    return {"message": "Student deleted successfully"}
