# End-to-end tests

They drive the real app in a browser, so they need the whole stack running on a fresh,
seeded database:

```bash
docker compose up -d db
cd backend
export DATABASE_URL=postgresql+psycopg://nirnay:nirnay@localhost:5432/nirnay_e2e   # an empty database
alembic upgrade head && python -m app.seed.load_catalogue
uvicorn app.main:app --port 8000

cd frontend
npm run dev
npx playwright install chromium     # once; or set CHROME_PATH to an installed Chrome
npm run e2e
```

`journey.e2e.js` signs up a new customer, fills in requirements with the form (no Gemini needed),
finds laptops, gets a verdict, adds the HP Victus 15 to the cart, approves and pays in the sandbox,
then checks the order page and the ownership dashboard. It runs at desktop and phone sizes, each with a
new email address. Each `npm run e2e` buys two units of sandbox stock (the seed gives 5 per
laptop), so reseed after two runs.
