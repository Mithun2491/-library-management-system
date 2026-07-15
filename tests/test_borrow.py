from datetime import timedelta
from threading import Thread

from app.core.database import utc_now
from app.models.book import Book, BookCondition, BookCopy, Genre
from app.models.borrow import BorrowRecord


def _borrow_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_return_on_time_zero_fine(client, member_token, book_with_one_copy):
    borrow_response = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    borrow_id = borrow_response.json()["id"]

    response = client.post(f"/return/{borrow_id}", headers=_borrow_headers(member_token))
    assert response.status_code == 200
    assert response.json()["borrow"]["fine_amount"] == "0.00"


def test_return_late_tier1_fine(client, member_user, member_token, db_session, book_with_one_copy):
    borrow = BorrowRecord(
        member_id=member_user.id,
        copy_id=book_with_one_copy.copies[0].id,
        borrowed_at=utc_now() - timedelta(days=20),
        due_at=utc_now() - timedelta(days=3, hours=25),
    )
    book_with_one_copy.copies[0].status = "BORROWED"
    db_session.add(borrow)
    db_session.commit()

    response = client.post(f"/return/{borrow.id}", headers=_borrow_headers(member_token))
    assert response.status_code == 200
    assert response.json()["borrow"]["fine_amount"] == "6.00"


def test_return_very_late_tiered_sum(client, member_user, member_token, db_session, book_with_one_copy):
    borrow = BorrowRecord(
        member_id=member_user.id,
        copy_id=book_with_one_copy.copies[0].id,
        borrowed_at=utc_now() - timedelta(days=30),
        due_at=utc_now() - timedelta(days=9, hours=25),
    )
    book_with_one_copy.copies[0].status = "BORROWED"
    db_session.add(borrow)
    db_session.commit()

    response = client.post(f"/return/{borrow.id}", headers=_borrow_headers(member_token))
    assert response.status_code == 200
    assert response.json()["borrow"]["fine_amount"] == "46.00"


def test_return_twice_is_idempotent(client, member_token, book_with_one_copy):
    borrow_response = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    borrow_id = borrow_response.json()["id"]

    first = client.post(f"/return/{borrow_id}", headers=_borrow_headers(member_token))
    second = client.post(f"/return/{borrow_id}", headers=_borrow_headers(member_token))

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["message"] == "Borrow record already returned"


def test_due_date_pushes_past_holiday(client, member_token, book_with_one_copy, holiday_tomorrow):
    response = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    assert response.status_code == 200
    due_at = response.json()["due_at"]
    assert holiday_tomorrow.date.isoformat() not in due_at


def test_same_book_cannot_be_borrowed_twice_while_active_but_can_after_return(client, member_token, book_with_one_copy):
    first = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    second = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    assert second.status_code == 400

    borrow_id = first.json()["id"]
    client.post(f"/return/{borrow_id}", headers=_borrow_headers(member_token))
    third = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    assert third.status_code == 200


def test_fines_me_lists_paid_and_unpaid(client, member_token, book_with_one_copy):
    borrow_response = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(member_token))
    borrow_id = borrow_response.json()["id"]
    client.post(f"/return/{borrow_id}", headers=_borrow_headers(member_token))
    response = client.get("/fines/me", headers=_borrow_headers(member_token))
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_fine_payment_is_idempotent(client, member_user, member_token, db_session, book_with_one_copy):
    borrow = BorrowRecord(
        member_id=member_user.id,
        copy_id=book_with_one_copy.copies[0].id,
        borrowed_at=utc_now() - timedelta(days=20),
        due_at=utc_now() - timedelta(days=10, hours=25),
        returned_at=utc_now(),
        is_returned=True,
        fine_amount="46.00",
        fine_paid=False,
    )
    db_session.add(borrow)
    db_session.commit()

    first = client.post(f"/fines/{borrow.id}/pay", headers=_borrow_headers(member_token))
    second = client.post(f"/fines/{borrow.id}/pay", headers=_borrow_headers(member_token))
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["message"] == "Fine already paid"


def test_concurrent_borrow_last_copy_exactly_one_succeeds(client, member_user, book_with_one_copy):
    client.post(
        "/auth/register",
        json={"email": "member2@example.com", "password": "secret123", "membership_category": "STUDENT"},
    )
    client.post("/auth/verify-email", json={"email": "member2@example.com", "code": "123456"})
    token1 = client.post("/auth/login", json={"email": "member@example.com", "password": "memberpass"}).json()["access_token"]
    token2 = client.post("/auth/login", json={"email": "member2@example.com", "password": "secret123"}).json()["access_token"]

    results = []

    def worker(token):
        response = client.post(f"/borrow/{book_with_one_copy.id}", headers=_borrow_headers(token))
        results.append(response.status_code)

    threads = [Thread(target=worker, args=(token1,)), Thread(target=worker, args=(token2,))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == [200, 409]
