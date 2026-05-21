new:
	docker compose exec -w /app api uv run python scripts/generate_user.py
	docker compose exec -w /app api uv run python scripts/generate_posts.py
	docker compose exec -w /app api uv run python scripts/generate_likes.py
	docker compose exec -w /app api uv run python scripts/generate_follows.py
	docker compose exec -w /app api uv run python scripts/generate_comments.py
	docker compose exec -w /app api uv run python scripts/add_bio.py
	docker compose exec -w /app api uv run python scripts/generate_mutual_follows.py

follow:
	docker compose exec -w /app api uv run python scripts/generate_mutual_follows.py	