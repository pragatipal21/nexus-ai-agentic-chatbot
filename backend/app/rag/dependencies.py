from app.rag.factories.vector_store_factory import create_vector_store

# TRANSITIONAL COMPATIBILITY MEASURE
# TODO: Remove this global singleton once the Chat Orchestrator / Master Agent
# centralizes dependency wiring and lifecycle management.
vector_store = create_vector_store()
