# Savita Khatal — Developer Portfolio (Flask)

Personal developer portfolio built with **Python**, **Flask**, **Flask-SQLAlchemy**, and **SQLite**, with a responsive dark navy & purple interface, live resume viewing/downloading, publication certificates, and an SMTP-backed contact form.

## Project Structure

```text
portfolio/
├── app.py                  # Flask application, routes, SQLite model, SMTP email sender
├── requirements.txt        # Production & local Python dependencies (includes gunicorn)
├── Procfile                # Process file for Gunicorn startup
├── render.yaml             # Render Blueprint configuration (auto-deploy enabled)
├── .env.example            # Safe environment variable template (no real secrets)
├── .gitignore              # Keeps .env, venv/, and instance/*.db out of Git
├── templates/
│   └── index.html          # Portfolio Jinja2 template
├── static/
│   ├── css/style.css
│   ├── js/script.js
│   ├── images/             # Profile photo, project screenshots, certificate scans
│   └── savita_resume_py.pdf
└── tests/
    └── test_contact_form.py
```

## Local Setup

1. Create and activate a virtual environment (Windows PowerShell):
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
   > **Note:** `gunicorn` runs on Linux/macOS (including Render). On native Windows, run the app locally with `python app.py`.
3. Create `.env` from `.env.example` and add your real values (never commit `.env`):
   ```env
   SECRET_KEY=<long-random-secret>
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USE_TLS=true
   MAIL_USE_SSL=false
   MAIL_USERNAME=your-gmail@gmail.com
   MAIL_PASSWORD=<16-letter-google-app-password>
   CONTACT_RECIPIENT_EMAIL=Savitakhatal96@gmail.com
   ```
4. Start locally:
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000`.
5. Run tests:
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Deploy to GitHub

Before pushing, verify that **`.env`** and **`instance/portfolio.db`** are NOT staged:

```powershell
git status
```

Then connect your GitHub repository and push (replace `<your-repo-url>` with your real repo URL):

```powershell
git remote add origin <your-repo-url>
git branch -M main
git add -A
git commit -m "Prepare Flask portfolio for Render deployment"
git push -u origin main
```

## Deploy to Render (Automatic Deployment)

### Option A — Using `render.yaml` (Blueprint)
1. Push this repository to GitHub.
2. Sign in to [Render](https://render.com) → **New +** → **Blueprint**.
3. Select your GitHub repository. Render reads `render.yaml` automatically (`autoDeploy: true`).
4. When prompted, fill in the secret environment variables:
   - `MAIL_USERNAME`
   - `MAIL_PASSWORD` (16-letter Google App Password — **not** your regular Gmail password)
   - `CONTACT_RECIPIENT_EMAIL` (`Savitakhatal96@gmail.com`)
5. Click **Apply** to start the build and deploy.

### Option B — Manual Web Service
1. Go to [Render](https://render.com) → **New +** → **Web Service** and connect your GitHub repository.
2. Configure:
   - **Runtime:** `Python`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --workers 1 --threads 4 --timeout 60`
   - **Auto-Deploy:** `Yes` (rebuilds automatically on every push to your default branch)
3. Add these **Environment Variables** in Render's dashboard:

   | Key | Value |
   | --- | --- |
   | `PYTHON_VERSION` | `3.13.7` |
   | `SECRET_KEY` | Generate a long random value |
   | `MAIL_SERVER` | `smtp.gmail.com` |
   | `MAIL_PORT` | `587` |
   | `MAIL_USE_TLS` | `true` |
   | `MAIL_USE_SSL` | `false` |
   | `MAIL_USERNAME` | Your Gmail sender address |
   | `MAIL_PASSWORD` | Your 16-letter Google App Password |
   | `CONTACT_RECIPIENT_EMAIL` | `Savitakhatal96@gmail.com` |

## Important Notes for Render

- **SQLite storage is ephemeral on Render's free tier:** Contact submissions saved to `instance/portfolio.db` reset whenever the service restarts or redeploys. Email delivery to `CONTACT_RECIPIENT_EMAIL` via SMTP ensures you keep every message permanently.
- **Single Gunicorn worker with threads (`--workers 1 --threads 4`):** Prevents SQLite write-lock conflicts and duplicate table creation races at startup while staying well within free-tier memory.
- **Case sensitivity:** Linux hosting is case-sensitive. Keep `static/savita_resume_py.pdf` lowercase to match `app.py` (`/resume`) and `templates/index.html`.
- **Gmail SMTP note:** Always use a **16-letter Google App Password** (with 2-Step Verification enabled). Never commit `.env` or passwords to GitHub.
- **Outbound SMTP ports on Render free tier:** Render's free web services restrict outbound SMTP ports (`25`, `465`, `587`). If contact form submissions time out on Render with a network/connection error, check Render logs and consider switching to an HTTPS email API (e.g., Resend, Brevo, or SendGrid) or upgrading to a paid Render instance.

## Post-Deploy Verification Checklist

- [ ] Home page (`/`) loads cleanly over HTTPS (`200 OK`)
- [ ] Profile photo, both project screenshots, CSS, JS, and both certificate images load
- [ ] `/resume`, **View Resume**, and **Download Resume** open/download `savita_resume_py.pdf`
- [ ] Both live project links open in new tabs
- [ ] Contact form sends an email to `Savitakhatal96@gmail.com` (check Render logs if an error occurs)
