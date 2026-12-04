# DSA Frontend (React + Vite)

This is the frontend single-page application built with React and Vite.

## Setup & Running

### 1. Install Dependencies
```bash
npm install
```

### 2. Run Development Server
```bash
npm run dev
```

The app will be available at [http://localhost:5173](http://localhost:5173).

API calls to `/api/*` are automatically proxied to the FastAPI backend running on port 8000 via `vite.config.js`.

### 3. Build for Production
```bash
npm run build
```
The compiled output will be generated in `dist/`.
