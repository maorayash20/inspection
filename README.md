# מערכת בדיקה ויזואלית חשמל

## העלאה ל-Railway (חינמי, 5 דקות)

1. כנס ל-railway.app והירשם עם GitHub
2. לחץ "New Project" → "Deploy from GitHub repo"
3. העלה את תיקיית זו ל-GitHub (או גרור לממשק)
4. Railway יבנה ויפרוס אוטומטית
5. קבל קישור כמו: https://inspection-xxx.railway.app

## העלאה ל-Render (חינמי)

1. כנס ל-render.com
2. New → Web Service → Connect GitHub repo
3. Build Command: pip install -r requirements.txt
4. Start Command: gunicorn server:app --bind 0.0.0.0:$PORT
5. קבל קישור קבוע לשיתוף עם הקבלן
