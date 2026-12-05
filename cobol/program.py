"""Apply the transaction in src/INPUT.DAT to the COBOL sequential files."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INPUT = ROOT / "src" / "INPUT.DAT"

ACCOUNT_WIDTH = 34
BOOK_WIDTH = 28
INPUT_WIDTH = 22


def read_records(path: Path, width: int) -> list[bytes]:
    """Read fixed-width sequential records without altering their bytes."""
    contents = path.read_bytes()
    if len(contents) % width:
        raise ValueError(f"{path} does not contain complete {width}-byte records")
    return [contents[i : i + width] for i in range(0, len(contents), width)]


def main() -> None:
    input_contents = INPUT.read_bytes()
    if not input_contents:
        print("Error: Input file is empty")
        return

    record = input_contents[:INPUT_WIDTH].ljust(INPUT_WIDTH, b" ")
    buyer, seller, book = record[:4], record[4:8], record[8:12]
    amount = int(record[12:22].strip() or b"0")

    accounts_path = DATA / "ACCOUNTS.DAT"
    books_path = DATA / "BOOKS.DAT"
    transactions_path = DATA / "TRANSACTIONS.DAT"
    accounts = read_records(accounts_path, ACCOUNT_WIDTH)
    books = read_records(books_path, BOOK_WIDTH)

    buyer_found = seller_found = False
    for account in accounts:
        buyer_found |= account[:4] == buyer
        seller_found |= account[:4] == seller

    book_found = valid_owner = False
    for book_record in books:
        if book_record[:4] == book:
            book_found = True
            if book_record[24:28] == seller:
                valid_owner = True

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    updated_accounts = []
    for account in accounts:
        balance = int(account[24:34])
        if account[:4] == buyer:
            balance -= amount
        if account[:4] == seller:
            balance += amount
        updated_accounts.append(account[:24] + f"{balance:010d}".encode("ascii"))
    accounts_path.write_bytes(b"".join(updated_accounts))

    updated_books = [
        book_record[:24] + buyer if book_record[:4] == book else book_record
        for book_record in books
    ]
    books_path.write_bytes(b"".join(updated_books))

    transaction = book + f"{amount:010d}".encode("ascii") + seller + buyer
    with transactions_path.open("ab") as transactions:
        transactions.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
