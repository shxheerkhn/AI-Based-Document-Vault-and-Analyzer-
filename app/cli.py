"""
AI Document Vault & Analyzer - Python CLI.

Communicates only with the FastAPI backend over HTTP. Never talks to
Supabase directly.
"""

import os
import sys

import requests

from app.config import settings

MENU = """
========================================
AI DOCUMENT VAULT & ANALYZER
========================================

1. Upload & Analyze Document
2. List Documents
3. View Document Details
4. Download Document
5. Update Document
6. Delete Document
0. Exit
"""


def _base_url() -> str:
    return settings.API_BASE_URL.rstrip("/")


def _print_error(exc: Exception):
    print(f"\n[ERROR] {exc}\n")


def _print_response_error(response: requests.Response):
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    print(f"\n[ERROR] ({response.status_code}) {detail}\n")


def upload_document():
    path = input("Path to PDF/TXT file: ").strip().strip('"')
    if not os.path.isfile(path):
        print("\n[ERROR] File not found.\n")
        return

    filename = os.path.basename(path)
    mime_type = "application/pdf" if filename.lower().endswith(".pdf") else "text/plain"

    try:
        with open(path, "rb") as f:
            files = {"file": (filename, f, mime_type)}
            response = requests.post(f"{_base_url()}/documents/upload", files=files, timeout=120)
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code == 201:
        doc = response.json()
        print("\nDocument uploaded and analyzed successfully:\n")
        _print_document(doc)
    else:
        _print_response_error(response)


def list_documents():
    try:
        response = requests.get(f"{_base_url()}/documents", timeout=30)
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code != 200:
        _print_response_error(response)
        return

    docs = response.json()
    if not docs:
        print("\nNo documents found.\n")
        return

    print(f"\n{len(docs)} document(s):\n")
    for doc in docs:
        print(f"  {doc['id']}  |  {doc['filename']}  |  {doc.get('category', '-')}")
    print()


def view_document_details():
    document_id = input("Document ID: ").strip()
    try:
        response = requests.get(f"{_base_url()}/documents/{document_id}", timeout=30)
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code != 200:
        _print_response_error(response)
        return

    print()
    _print_document(response.json())


def download_document():
    document_id = input("Document ID: ").strip()
    dest_dir = input("Save to directory (default: current directory): ").strip() or "."

    try:
        response = requests.get(
            f"{_base_url()}/documents/{document_id}/download", timeout=60
        )
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code != 200:
        _print_response_error(response)
        return

    content_disposition = response.headers.get("content-disposition", "")
    filename = "downloaded_file"
    if "filename=" in content_disposition:
        filename = content_disposition.split("filename=")[-1].strip('"')

    dest_path = os.path.join(dest_dir, filename)
    with open(dest_path, "wb") as f:
        f.write(response.content)

    print(f"\nSaved to {dest_path}\n")


def update_document():
    document_id = input("Document ID to update: ").strip()
    path = input("Path to replacement PDF/TXT file: ").strip().strip('"')
    if not os.path.isfile(path):
        print("\n[ERROR] File not found.\n")
        return

    filename = os.path.basename(path)
    mime_type = "application/pdf" if filename.lower().endswith(".pdf") else "text/plain"

    try:
        with open(path, "rb") as f:
            files = {"file": (filename, f, mime_type)}
            response = requests.put(
                f"{_base_url()}/documents/{document_id}", files=files, timeout=120
            )
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code == 200:
        print("\nDocument updated successfully:\n")
        _print_document(response.json())
    else:
        _print_response_error(response)


def delete_document():
    document_id = input("Document ID to delete: ").strip()
    confirm = input(f"Are you sure you want to delete '{document_id}'? (y/N): ").strip().lower()
    if confirm != "y":
        print("\nCancelled.\n")
        return

    try:
        response = requests.delete(f"{_base_url()}/documents/{document_id}", timeout=30)
    except requests.exceptions.RequestException as exc:
        _print_error(exc)
        return

    if response.status_code == 200:
        print(f"\nDocument '{document_id}' deleted.\n")
    else:
        _print_response_error(response)


def _print_document(doc: dict):
    print(f"  ID:          {doc.get('id')}")
    print(f"  Filename:    {doc.get('filename')}")
    print(f"  File type:   {doc.get('file_type')}")
    print(f"  File size:   {doc.get('file_size')} bytes")
    print(f"  Title:       {doc.get('title')}")
    print(f"  Summary:     {doc.get('summary')}")
    print(f"  Category:    {doc.get('category')}")
    print(f"  Keywords:    {', '.join(doc.get('keywords') or [])}")
    print(f"  Created at:  {doc.get('created_at')}")
    print(f"  Updated at:  {doc.get('updated_at')}")
    print()


def main():
    actions = {
        "1": upload_document,
        "2": list_documents,
        "3": view_document_details,
        "4": download_document,
        "5": update_document,
        "6": delete_document,
    }

    while True:
        print(MENU)
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Goodbye.")
            sys.exit(0)

        action = actions.get(choice)
        if action is None:
            print("\nInvalid option.\n")
            continue

        action()


if __name__ == "__main__":
    main()
