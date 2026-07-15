from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.book import Book, BookCondition, BookCopy, BookCopyStatus, BookRating, Genre
from app.models.borrow import BorrowRecord
from app.models.holiday import Holiday
from app.models.notification import Notification, NotificationType
from app.models.reservation import Reservation, ReservationStatus
from app.models.user import MembershipCategory, User, UserRole


@pytest.fixture(scope="session")
def db_url(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test.db"
    return f"sqlite:///{db_file}"


@pytest.fixture(scope="session")
def engine(db_url):
    engine = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)
    yield engine


@pytest.fixture(scope="session")
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True, expire_on_commit=False)


@pytest.fixture(autouse=True)
def reset_database(engine):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture(scope="function")
def db_session(session_factory):
    session = session_factory()
    yield session
    session.close()


@pytest.fixture(scope="function")
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_user(db_session: Session):
    user = User(
        email="admin@example.com",
        password_hash=hash_password("adminpass"),
        role=UserRole.ADMIN,
        is_email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def member_user(db_session: Session):
    user = User(
        email="member@example.com",
        password_hash=hash_password("memberpass"),
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def unverified_member(db_session: Session):
    user = User(
        email="unverified@example.com",
        password_hash=hash_password("memberpass"),
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=False,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def admin_token(client, admin_user):
    response = client.post("/auth/login", json={"email": admin_user.email, "password": "adminpass"})
    return response.json()["access_token"]


@pytest.fixture
def member_token(client, member_user):
    response = client.post("/auth/login", json={"email": member_user.email, "password": "memberpass"})
    return response.json()["access_token"]


@pytest.fixture
def second_member_user(db_session: Session):
    user = User(
        email="member2@example.com",
        password_hash=hash_password("member2pass"),
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def second_member_token(client, second_member_user):
    response = client.post("/auth/login", json={"email": second_member_user.email, "password": "member2pass"})
    return response.json()["access_token"]


@pytest.fixture
def third_member_user(db_session: Session):
    user = User(
        email="member3@example.com",
        password_hash=hash_password("member3pass"),
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def third_member_token(client, third_member_user):
    response = client.post("/auth/login", json={"email": third_member_user.email, "password": "member3pass"})
    return response.json()["access_token"]


@pytest.fixture
def book_with_one_copy(db_session: Session):
    genre = Genre(name="Fiction")
    book = Book(title="1984", author="George Orwell", isbn="123", publication_year=1949, genres=[genre])
    db_session.add(book)
    db_session.flush()
    copy = BookCopy(book_id=book.id, condition=BookCondition.GOOD, status=BookCopyStatus.AVAILABLE)
    db_session.add(copy)
    db_session.commit()
    db_session.refresh(book)
    return book


@pytest.fixture
def holiday_tomorrow(db_session: Session):
    holiday = Holiday(date=(datetime.now(timezone.utc) + timedelta(days=14)).date(), description="Holiday")
    db_session.add(holiday)
    db_session.commit()
    return holiday


@pytest.fixture
def auth_headers():
    def _headers(token: str):
        return {"Authorization": f"Bearer {token}"}

    return _headers
