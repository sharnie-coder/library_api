from fastapi import FastAPI, HTTPException, Depends
from sqlmodel import SQLModel, Session, select
from typing import List
from datetime import datetime

from database.session import engine, get_session
from models.book import Book, BookCreate, BookUpdate
from models.category import Category


# Create database tables
SQLModel.metadata.create_all(engine)


app = FastAPI(
    title="Library API",
    description="A simple library management API",
    version="1.0.0"
)


# Home endpoint
@app.get("/")
def root():
    """Welcome message for the API"""
    return {"message": "Welcome to the Library API"}


# ---------------- BOOK ENDPOINTS ----------------


# Create a book
@app.post("/books", response_model=Book)
def create_book(
    book: BookCreate,
    session: Session = Depends(get_session)
):
    """Create a new book"""
    db_book = Book(**book.model_dump())

    session.add(db_book)
    session.commit()
    session.refresh(db_book)

    return db_book


# Get all books
@app.get("/books", response_model=List[Book])
def list_books(
    skip: int = 0,
    limit: int = 10,
    available: bool | None = None,
    session: Session = Depends(get_session)
):
    """List all books with optional filters"""
    query = select(Book)

    if available is not None:
        query = query.where(Book.available == available)

    return session.exec(
        query.offset(skip).limit(limit)
    ).all()


# Search books
# NOTE: This MUST be declared before /books/{book_id},
# otherwise FastAPI matches "/books/search" to the
# {book_id} path parameter first and 422s trying to
# convert "search" to an int.
@app.get("/books/search", response_model=List[Book])
def search_books(
    q: str | None = None,
    author: str | None = None,
    title: str | None = None,
    session: Session = Depends(get_session)
):
    """Search for books by author, title, or a general query matching either"""
    query = select(Book)

    if q:
        query = query.where(
            (Book.title.contains(q)) |
            (Book.author.contains(q))
        )

    if author:
        query = query.where(
            Book.author.contains(author)
        )

    if title:
        query = query.where(
            Book.title.contains(title)
        )

    return session.exec(query).all()


# Get book by ID
@app.get("/books/{book_id}", response_model=Book)
def get_book(
    book_id: int,
    session: Session = Depends(get_session)
):
    """Get a specific book by ID"""
    book = session.get(Book, book_id)

    if not book:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )

    return book


# Update book
@app.patch("/books/{book_id}", response_model=Book)
def update_book(
    book_id: int,
    book_update: BookUpdate,
    session: Session = Depends(get_session)
):
    """Update a book (only the fields provided are changed)"""
    book = session.get(Book, book_id)

    if not book:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )

    update_data = book_update.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(book, field, value)

    book.updated_at = datetime.utcnow()

    session.commit()
    session.refresh(book)

    return book


# Delete book
@app.delete("/books/{book_id}")
def delete_book(
    book_id: int,
    session: Session = Depends(get_session)
):
    """Delete a book"""
    book = session.get(Book, book_id)

    if not book:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )

    session.delete(book)
    session.commit()

    return {
        "message": "Book deleted successfully"
    }


# ---------------- CATEGORY ENDPOINTS ----------------


# Create category
@app.post("/categories", response_model=Category)
def create_category(
    name: str,
    session: Session = Depends(get_session)
):
    """Create a new category"""
    category = Category(name=name)

    session.add(category)
    session.commit()
    session.refresh(category)

    return category


# Get all categories
@app.get("/categories", response_model=List[Category])
def list_categories(
    session: Session = Depends(get_session)
):
    """List all categories"""
    return session.exec(select(Category)).all()


# Get category by ID
@app.get("/categories/{category_id}", response_model=Category)
def get_category(
    category_id: int,
    session: Session = Depends(get_session)
):
    """Get a specific category by ID"""
    category = session.get(Category, category_id)

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    return category