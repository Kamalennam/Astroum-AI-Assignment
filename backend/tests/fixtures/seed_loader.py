"""Re-export for tests — runtime app uses Supabase only."""

from backend.seed.loader import load_seed_data

__all__ = ["load_seed_data"]
