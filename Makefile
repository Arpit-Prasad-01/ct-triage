.PHONY: dev test app web docker clean

dev:            ## run backend (demo mode if no models)
	cd backend && uvicorn app.main:app --reload --port 8000

test:           ## backend tests
	cd backend && pytest -q

app:            ## Streamlit clinician app
	cd streamlit_app && streamlit run app.py

web:            ## website dev server
	cd website && npm install && npm run dev

docker:         ## offline build: backend + Streamlit
	docker-compose up --build

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
