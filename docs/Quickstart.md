# VaaniVerse Quickstart (MVP)

## Prerequisites
- Python 3.11+
- Node 18+

## Backend (Django)
```bash
cd backend
python manage.py migrate
python manage.py runserver
```
Backend runs at http://localhost:8000

## Frontend (React)
Create `frontend/.env`:
```
REACT_APP_API_URL=http://localhost:8000/api
```
Then start:
```bash
cd frontend
npm start
```
Frontend runs at http://localhost:3000

## Flow
1. Sign up (or login)
2. Upload an image (png/jpg/jpeg or small pdf <5MB)
3. Click Process → opens document page with placeholder OCR text and detected languages
4. Search page: query by filename or text

## Notes
- Languages are best-effort (langdetect). OCR is placeholder; integrate pytesseract/easyocr next.
- Use different emails for separate accounts.
